import sys, pathlib, io, wave
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pytest
from fastapi.testclient import TestClient
import app as m

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'test.db'))
    for k in ['GROQ_API_KEY','GEMINI_API_KEY','TEACHER_PIN','DAILY_GEMINI_CALLS','DAILY_AUDIO_SECONDS','OPENROUTER_API_KEY','OPENROUTER_MODEL','TEXT_PROVIDER','DAILY_OPENROUTER_CALLS','GROQ_TEXT_MODEL','DAILY_GROQ_TEXT_CALLS']:monkeypatch.delenv(k,raising=False)
    return TestClient(m.app)

def qfixture():
    return [{'question':f'Test question {i}?','concept':f'Concept {i}','segment':0,'criteria':['One','Two']} for i in range(3)]
def make_lecture(client,monkeypatch):
    monkeypatch.setattr(m,'text_llm',lambda *a,**k:qfixture())
    r=client.post('/api/teacher/import',data={'title':'Test lecture','url':m.DEFAULT['url'],'mode':'text','count':3,'transcript':'Test-only lecture passage. '*10,'consent':'true'})
    assert r.status_code==200,r.text
    return r.json()['id']
def create_attempt(client,monkeypatch):
    lid=make_lecture(client,monkeypatch)
    assert client.post(f'/api/teacher/{lid}/publish').status_code==200
    r=client.post('/api/attempts',json={'lecture_id':lid,'student':'Test alias','language':'English','consent':True}); assert r.status_code==200
    return lid,r.json()['id']
def test_no_keys(client):
    assert client.get('/').status_code==200
    assert not client.get('/api/status').json()['groq']
    assert client.get('/api/lectures').json()==[]
    r=client.post('/api/teacher/import',data={'title':'Test','url':m.DEFAULT['url'],'mode':'youtube','count':3,'consent':'true'}); assert r.status_code==503

def test_invalid_url(client):
    assert client.post('/api/teacher/import',data={'title':'Test','url':'https://evil.test/watch?v=0aTqLPoInmU','mode':'youtube','count':3,'consent':'true'}).status_code==400

def test_pin(client,monkeypatch):
    monkeypatch.setenv('TEACHER_PIN','secret')
    assert client.get('/api/teacher/lectures').status_code==403
    assert client.get('/api/teacher/lectures',headers={'X-Teacher-Pin':'secret'}).status_code==200

def test_publish_and_student_privacy(client,monkeypatch):
    lid=make_lecture(client,monkeypatch)
    assert client.get('/api/lectures').json()==[]
    data={'lecture_id':lid,'student':'Alias','language':'English','consent':True}
    assert client.post('/api/attempts',json=data).status_code==409
    client.post(f'/api/teacher/{lid}/publish')
    r=client.post('/api/attempts',json=data); assert r.status_code==200
    assert set(r.json()['questions'][0])=={'id','question'}
    assert 'questions' not in client.get('/api/lectures').json()[0]

def test_end_to_end_mocked(client,monkeypatch):
    lid,aid=create_attempt(client,monkeypatch)
    assert client.post(f'/api/attempts/{aid}/submit').status_code==400
    monkeypatch.setattr(m,'audio_transcribe',lambda *a:[{'text':'Test spoken text'}])
    r=client.post(f'/api/attempts/{aid}/transcribe',files={'audio':('test.wav',b'test','audio/wav')}); assert r.json()['text']=='Test spoken text'
    for i in range(1,4): assert client.put(f'/api/attempts/{aid}/answer',json={'question_id':i,'text':'Test spoken text','confirmed':True}).status_code==200
    monkeypatch.setattr(m,'text_llm',lambda *a,**k:[{'id':i,'met':[True,False],'feedback':'Test feedback','review':False} for i in range(1,4)])
    r=client.post(f'/api/attempts/{aid}/submit'); assert r.status_code==200 and r.json()['total']==15
    assert client.post(f'/api/attempts/{aid}/submit').json()['total']==15
    assert client.get(f'/api/teacher/{lid}/results').json()['concepts'][0]['mean']==5
    assert 'Test alias' in client.get(f'/api/teacher/{lid}/csv').text
    assert client.put(f'/api/attempts/{aid}/answer',json={'question_id':1,'text':'changed','confirmed':True}).status_code==409

def test_invalid_grading_and_abstention(client,monkeypatch):
    lid,aid=create_attempt(client,monkeypatch)
    monkeypatch.setattr(m,'audio_transcribe',lambda *a:[{'text':'Test'}])
    client.post(f'/api/attempts/{aid}/transcribe',files={'audio':('test.wav',b'test','audio/wav')})
    for i in range(1,4):client.put(f'/api/attempts/{aid}/answer',json={'question_id':i,'text':'Test','confirmed':True})
    monkeypatch.setattr(m,'text_llm',lambda *a,**k:[])
    assert client.post(f'/api/attempts/{aid}/submit').status_code==502
    assert client.get(f'/api/attempts/{aid}').json()['results'] is None
    monkeypatch.setattr(m,'text_llm',lambda *a,**k:[{'id':i,'met':[True,False],'feedback':'Test','review':i==1} for i in range(1,4)])
    assert client.post(f'/api/attempts/{aid}/submit').json()['total'] is None
    assert client.get(f'/api/teacher/{lid}/results').json()['concepts'][0]['n']==0

def test_quota(client,monkeypatch):
    monkeypatch.setenv('DAILY_GEMINI_CALLS','1');m.reserve('gemini',1)
    with pytest.raises(m.HTTPException) as e:m.reserve('gemini',1)
    assert e.value.status_code==429

def test_real_ffmpeg_mocked_provider(client,monkeypatch):
    import shutil
    if not shutil.which('ffmpeg'):pytest.skip('ffmpeg not installed')
    monkeypatch.setenv('GROQ_API_KEY','test-only')
    monkeypatch.setattr(m,'request',lambda *a,**k:{'text':'test-only text','segments':[{'start':0,'end':1,'text':'test-only text'}]})
    b=io.BytesIO()
    with wave.open(b,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b'\x00\x00'*16000)
    assert m.audio_transcribe(b.getvalue(),'English',90)[0]['text']=='test-only text'

def test_translation_cache(client,monkeypatch):
    lid=make_lecture(client,monkeypatch);client.post(f'/api/teacher/{lid}/publish')
    calls=[]
    def translate(*a,**k):calls.append(1);return ['Test Telugu A','Test Telugu B','Test Telugu C']
    monkeypatch.setattr(m,'text_llm',translate)
    for n in ['A','B']:
        assert client.post('/api/attempts',json={'lecture_id':lid,'student':n,'language':'Telugu','consent':True}).status_code==200
    assert len(calls)==1

def test_video_import_mocked(client,monkeypatch):
    monkeypatch.setattr(m,'gemini',lambda p,video=None:[{'start':0,'end':60,'text':'test-only notes'}])
    monkeypatch.setattr(m,'text_llm',lambda p,**k:qfixture())
    r=client.post('/api/teacher/import',data={'title':'Test','url':m.DEFAULT['url'],'mode':'youtube','count':3,'consent':'true'})
    assert r.status_code==200 and 'not verbatim' in r.json()['source']


def test_no_typed_bypass(client,monkeypatch):
    _,aid=create_attempt(client,monkeypatch)
    assert client.put(f'/api/attempts/{aid}/answer',json={'question_id':1,'text':'typed answer','confirmed':True}).status_code==400

def test_provider_parsing(client,monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY','test-only')
    monkeypatch.setattr(m,'request',lambda *a,**k:{'steps':[{'type':'model_output','content':[{'type':'text','text':'[{"start":0,"end":60,"text":"test notes"}]'}]}]})
    assert m.gemini('test',m.DEFAULT['url'])[0]['end']==60
    monkeypatch.setattr(m,'request',lambda *a,**k:{'candidates':[{'content':{'parts':[{'text':'[true]'}]}}]})
    assert m.gemini('test')==[True]


def test_openrouter_free_payload_and_parsing(client,monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY','test-only')
    def mock(url,headers,**kwargs):
        assert url=='https://openrouter.ai/api/v1/chat/completions'
        assert kwargs['json']['model']=='openrouter/free'
        assert kwargs['json']['provider']['max_price']=={'prompt':0,'completion':0}
        return {'choices':[{'finish_reason':'stop','message':{'content':'{"result":[true]}'}}]}
    monkeypatch.setattr(m,'request',mock)
    assert m.text_llm('test')==[True]
    monkeypatch.setenv('OPENROUTER_MODEL','openrouter/auto')
    with pytest.raises(m.HTTPException) as e:m.text_llm('test')
    assert e.value.status_code==503


def test_openrouter_budget_independent(client,monkeypatch):
    monkeypatch.setenv('DAILY_GEMINI_CALLS','0')
    monkeypatch.setenv('DAILY_OPENROUTER_CALLS','1')
    monkeypatch.setenv('OPENROUTER_API_KEY','test-only')
    monkeypatch.setattr(m,'request',lambda *a,**k:{'choices':[{'finish_reason':'stop','message':{'content':'{"result":[]}'}}]})
    assert m.text_llm('test')==[]
    with pytest.raises(m.HTTPException) as e:m.text_llm('test')
    assert e.value.status_code==429 and 'openrouter' in e.value.detail


def test_cache_survives_failed_question_generation(client,monkeypatch):
    calls=[]
    def video(*a,**k):calls.append('video');return [{'start':0,'end':60,'text':'test-only source'}]
    def failed(*a,**k):calls.append('questions');m.fail(429,'test-only quota')
    monkeypatch.setattr(m,'gemini',video);monkeypatch.setattr(m,'text_llm',failed)
    data={'title':'Test','url':m.DEFAULT['url'],'mode':'youtube','count':3,'consent':'true'}
    assert client.post('/api/teacher/import',data=data).status_code==429
    def success(*a,**k):calls.append('questions');return qfixture()
    monkeypatch.setattr(m,'text_llm',success)
    assert client.post('/api/teacher/import',data=data).status_code==200
    assert client.post('/api/teacher/import',data=data).status_code==200
    assert calls==['video','questions','questions']
    assert client.post('/api/teacher/import',data={**data,'refresh_questions':'true'}).status_code==200
    assert calls[-1]=='questions' and calls.count('video')==1 and calls.count('questions')==3


def test_transcript_no_gemini(client,monkeypatch):
    monkeypatch.setattr(m,'gemini',lambda *a,**k:pytest.fail('Gemini must not be called'))
    assert make_lecture(client,monkeypatch)


def test_openrouter_truncated_output_rejected(client,monkeypatch):
    monkeypatch.setenv('OPENROUTER_API_KEY','test-only')
    monkeypatch.setattr(m,'request',lambda *a,**k:{'choices':[{'finish_reason':'length','message':{'content':'{"result":[]}'}}]})
    with pytest.raises(m.HTTPException) as e:m.text_llm('test')
    assert e.value.status_code==502


def test_cache_refresh_source(client,monkeypatch):
    calls=[]
    def video(*a,**k):calls.append(1);return [{'start':0,'end':60,'text':'test-only notes'}]
    monkeypatch.setattr(m,'gemini',video);monkeypatch.setattr(m,'text_llm',lambda *a,**k:qfixture())
    data={'title':'Test','url':m.DEFAULT['url'],'mode':'youtube','count':3,'consent':'true'}
    assert client.post('/api/teacher/import',data=data).status_code==200
    assert client.post('/api/teacher/import',data={**data,'refresh_source':'true'}).status_code==200
    assert len(calls)==2


def test_groq_text_payload(client,monkeypatch):
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    monkeypatch.setenv('GROQ_API_KEY','test-only')
    def mock(url,headers,**kwargs):
        assert url=='https://api.groq.com/openai/v1/chat/completions'
        assert kwargs['json']['model']=='openai/gpt-oss-20b'
        assert kwargs['json']['response_format']=={'type':'json_object'}
        return {'choices':[{'finish_reason':'stop','message':{'content':'{"result":[true]}'}}]}
    monkeypatch.setattr(m,'request',mock)
    assert m.text_llm('test')==[True]


def test_groq_budget_and_no_fallback(client,monkeypatch):
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    monkeypatch.setenv('GROQ_API_KEY','test-only')
    monkeypatch.setenv('DAILY_GROQ_TEXT_CALLS','1')
    monkeypatch.setenv('DAILY_GEMINI_CALLS','0')
    monkeypatch.setenv('DAILY_OPENROUTER_CALLS','0')
    monkeypatch.setattr(m,'request',lambda *a,**k:{'choices':[{'finish_reason':'stop','message':{'content':'{"result":[]}'}}]})
    assert m.text_llm('test')==[]
    with pytest.raises(m.HTTPException) as e:m.text_llm('test')
    assert e.value.status_code==429 and 'groq_text' in e.value.detail


def test_groq_rejects_incomplete_output(client,monkeypatch):
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    monkeypatch.setenv('GROQ_API_KEY','test-only')
    monkeypatch.setattr(m,'request',lambda *a,**k:{'choices':[{'finish_reason':'length','message':{'content':'{"result":[]}'}}]})
    with pytest.raises(m.HTTPException) as e:m.text_llm('test')
    assert e.value.status_code==502


def test_groq_strict_schema_payload(client,monkeypatch):
    import json
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    monkeypatch.setenv('GROQ_API_KEY','test-only')
    def mock(url,headers,**kwargs):
        fmt=kwargs['json']['response_format']
        assert fmt['type']=='json_schema' and fmt['json_schema']['strict'] is True
        root=fmt['json_schema']['schema']
        assert root['required']==['result'] and root['additionalProperties'] is False
        item=root['properties']['result']['items']
        assert item['properties']['segment']=={'type':'integer','enum':[0,1]}
        assert set(item['required'])=={'question','concept','segment','criteria'}
        assert item['additionalProperties'] is False
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'result':qfixture()})}}]}
    monkeypatch.setattr(m,'request',mock)
    assert m.text_llm('test',schema=m.question_schema([{},{}]))==qfixture()


def test_groq_repairs_invalid_reference_without_reimport(client,monkeypatch):
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    calls=[]
    def video(*a,**k):
        calls.append('video');return [{'start':0,'end':60,'text':'test-only notes'}]
    def question(prompt,schema=None):
        calls.append('question')
        assert schema['items']['properties']['segment']['enum']==[0]
        qs=qfixture()
        if calls.count('question')==1: qs[0]['segment']=60
        else: assert 'Question 1: evidence segment must be an integer from 0 to 0' in prompt
        return qs
    monkeypatch.setattr(m,'gemini',video);monkeypatch.setattr(m,'text_llm',question)
    data={'title':'Test','url':m.DEFAULT['url'],'mode':'youtube','count':3,'consent':'true'}
    assert client.post('/api/teacher/import',data=data).status_code==200
    assert client.post('/api/teacher/import',data=data).status_code==200
    assert calls==['video','question','question']


def test_groq_bounded_repair_fails_closed(client,monkeypatch):
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    calls=[]
    def bad(*a,**k):
        calls.append(1); qs=qfixture();qs[0]['segment']=True;return qs
    monkeypatch.setattr(m,'text_llm',bad)
    data={'title':'Test','url':m.DEFAULT['url'],'mode':'text','count':3,'consent':'true','transcript':'Test-only lecture passage. '*10}
    r=client.post('/api/teacher/import',data=data)
    assert r.status_code==502 and 'Question 1: evidence segment' in r.json()['detail']
    assert len(calls)==2 and client.get('/api/teacher/lectures').json()==[]
    with m.db() as c:
        assert c.execute('SELECT COUNT(*) FROM source_cache').fetchone()[0]==1
        assert c.execute('SELECT COUNT(*) FROM question_cache').fetchone()[0]==0


def test_groq_no_repair_on_quota(client,monkeypatch):
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    calls=[]
    def quota(*a,**k): calls.append(1);m.fail(429,'quota')
    monkeypatch.setattr(m,'text_llm',quota)
    data={'title':'Test','url':m.DEFAULT['url'],'mode':'text','count':3,'consent':'true','transcript':'Test-only lecture passage. '*10}
    assert client.post('/api/teacher/import',data=data).status_code==429
    assert len(calls)==1


def test_grading_schema_has_boolean_criteria_and_allowed_ids():
    schema=m.grading_schema([{'id':1},{'id':2}])['items']
    assert schema['properties']['id']['enum']==[1,2]
    assert schema['properties']['met']['items']=={'type':'boolean'}
    assert schema['properties']['review']=={'type':'boolean'}


def saved_attempt(client,monkeypatch):
    lid,aid=create_attempt(client,monkeypatch)
    monkeypatch.setattr(m,'audio_transcribe',lambda *a:[{'text':'Test spoken answer'}])
    assert client.post(f'/api/attempts/{aid}/transcribe',files={'audio':('test.wav',b'test','audio/wav')}).status_code==200
    for i in range(1,4):
        assert client.put(f'/api/attempts/{aid}/answer',json={'question_id':i,'text':'Test spoken answer','confirmed':True}).status_code==200
    monkeypatch.setenv('TEXT_PROVIDER','groq')
    return lid,aid


def keyed_fixture():
    return {f'q_{i}':{'met':{'c_2':False,'c_1':True},'feedback':'Test feedback','review':False} for i in range(1,4)}


def test_groq_keyed_grade_schema_exact_shape():
    qs=[{'id':1,'criteria':['A']},{'id':2,'criteria':['A','B','C']}]
    schema=m.keyed_grading_schema(qs)
    assert schema['required']==['q_1','q_2'] and schema['additionalProperties'] is False
    for i,n in [(1,1),(2,3)]:
        fields=schema['properties'][f'q_{i}']['properties']['met']
        assert fields['required']==[f'c_{j}' for j in range(1,n+1)]
        assert fields['additionalProperties'] is False
        assert all(x=={'type':'boolean'} for x in fields['properties'].values())


def test_groq_grading_end_to_end_strict_request(client,monkeypatch):
    import json
    lid,aid=saved_attempt(client,monkeypatch)
    # Restore actual provider wrapper after the lecture fixture patched it.
    monkeypatch.setattr(m,'text_llm',lambda prompt,schema=None:m.groq_text(prompt,schema))
    monkeypatch.setenv('GROQ_API_KEY','test-only')
    calls=[]
    def mock(url,headers,**kwargs):
        calls.append(1)
        fmt=kwargs['json']['response_format']
        assert fmt['json_schema']['strict'] is True
        assert fmt['json_schema']['schema']['properties']['result']['required']==['q_1','q_2','q_3']
        assert 'c_1' in kwargs['json']['messages'][1]['content']
        return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'result':keyed_fixture()})}}]}
    monkeypatch.setattr(m,'request',mock)
    r=client.post(f'/api/attempts/{aid}/submit'); assert r.status_code==200,r.text
    assert r.json()['total']==15 and r.json()['grades'][0]['met']==[True,False]
    assert client.post(f'/api/attempts/{aid}/submit').json()==r.json() and len(calls)==1
    assert client.get(f'/api/teacher/{lid}/results').json()['students'][0]['results']['total']==15


def test_groq_grading_repair_preserves_answers(client,monkeypatch):
    lid,aid=saved_attempt(client,monkeypatch); calls=[]
    def grade(prompt,schema=None):
        calls.append(prompt); value=keyed_fixture()
        if len(calls)==1: del value['q_2']['met']['c_2']
        else: assert 'Question 2: expected exactly 2 named boolean rubric decisions.' in prompt
        return value
    monkeypatch.setattr(m,'text_llm',grade)
    assert client.post(f'/api/attempts/{aid}/submit').json()['total']==15
    assert len(calls)==2 and len(client.get(f'/api/attempts/{aid}').json()['answers'])==3


def test_groq_bad_grading_fails_closed_and_resumes(client,monkeypatch):
    lid,aid=saved_attempt(client,monkeypatch); calls=[]
    def bad(*a,**k):
        calls.append(1); value=keyed_fixture(); value['q_1']['met']['c_1']='true'; return value
    monkeypatch.setattr(m,'text_llm',bad)
    r=client.post(f'/api/attempts/{aid}/submit'); assert r.status_code==502 and 'Question 1' in r.json()['detail']
    assert len(calls)==2
    saved=client.get(f'/api/attempts/{aid}').json(); assert saved['results'] is None and len(saved['answers'])==3
    assert client.get(f'/api/teacher/{lid}/results').json()['students']==[]
    monkeypatch.setattr(m,'text_llm',lambda *a,**k:keyed_fixture())
    assert client.post(f'/api/attempts/{aid}/submit').json()['total']==15


def test_groq_grade_no_retry_on_rate_limit(client,monkeypatch):
    lid,aid=saved_attempt(client,monkeypatch); calls=[]
    def quota(*a,**k):calls.append(1);m.fail(429,'quota')
    monkeypatch.setattr(m,'text_llm',quota)
    assert client.post(f'/api/attempts/{aid}/submit').status_code==429 and len(calls)==1
    assert len(client.get(f'/api/attempts/{aid}').json()['answers'])==3


def test_groq_keyed_review_no_invented_score(client,monkeypatch):
    lid,aid=saved_attempt(client,monkeypatch)
    val=keyed_fixture();val['q_3']['review']=True
    monkeypatch.setattr(m,'text_llm',lambda *a,**k:val)
    r=client.post(f'/api/attempts/{aid}/submit').json()
    assert r['total'] is None and r['grades'][2]['score'] is None
