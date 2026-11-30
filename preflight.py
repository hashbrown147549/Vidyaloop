"""Run inside container. Never prints keys. One actual selected text-model request."""
import os, sys, httpx
import app
ok=True
for name,env,endpoint,header,model,required in [
 ('Groq','GROQ_API_KEY','https://api.groq.com/openai/v1/models',{'Authorization':'Bearer '+app.key('GROQ_API_KEY')},os.getenv('GROQ_STT_MODEL','whisper-large-v3'),True),
 ('Gemini','GEMINI_API_KEY','https://generativelanguage.googleapis.com/v1beta/models',{'x-goog-api-key':app.key('GEMINI_API_KEY')},os.getenv('GEMINI_MODEL','gemini-3.1-flash-lite'),os.getenv('TEXT_PROVIDER','openrouter')=='gemini'),
 ('OpenRouter','OPENROUTER_API_KEY','https://openrouter.ai/api/v1/key',{'Authorization':'Bearer '+app.key('OPENROUTER_API_KEY')},os.getenv('OPENROUTER_MODEL','openrouter/free'),os.getenv('TEXT_PROVIDER','openrouter')=='openrouter')]:
    if not app.key(env):
        print(f'{name}: key not set'+(' (required)' if required else ' (optional for current workflow)'));ok=ok and not required;continue
    try:
        response=httpx.get(endpoint,headers=header,timeout=30);response.raise_for_status();data=response.json()
        if name=='OpenRouter': print(f'{name}: key authorized, configured route {model}')
        else:
            ids=[x.get('id') or x.get('name','').removeprefix('models/') for x in data.get('data',data.get('models',[]))]
            print(f'{name}: key authorized, configured model {model}: '+('listed' if model in ids else 'not in first model-list page (check console)'))
            if name=='Groq' and os.getenv('TEXT_PROVIDER')=='groq':
                tm=os.getenv('GROQ_TEXT_MODEL','openai/gpt-oss-20b'); print(f'Groq text model {tm}: '+('listed' if tm in ids else 'not listed (check console)'))
    except Exception as e:
        print(f'{name}: check failed ({type(e).__name__}); verify account/key.');ok=ok and not required
try:
    r=app.text_llm('Return an object with exactly one field named ok, set to the JSON boolean true, not a string. Use the result envelope only if required by the system.',schema=app.object_schema(ok={'type':'boolean','enum':[True]}))
    if not isinstance(r,dict) or r.get('ok') is not True:
        raise ValueError('Unexpected preflight response structure; expected ok=true.')
    print(f'{os.getenv("TEXT_PROVIDER","openrouter")} actual text generation: PASS')
except Exception as e:
    print('Actual text generation: FAIL',getattr(e,'detail',str(e) if isinstance(e,ValueError) else type(e).__name__));ok=False
print('Groq actual transcription and Gemini YouTube input still require live app tests. No Gemini generation was requested unless TEXT_PROVIDER=gemini.')
sys.exit(0 if ok else 1)
