"""Read-only audit of source, with behavioral checks confined to a temp directory."""
import ast,base64,ctypes as C,datetime,email.message,hashlib,io,json,os,queue,re,shlex,shutil,stat,subprocess,sys,tempfile,threading,time,types,typing,urllib.request,urllib.parse,urllib.error,uuid,wave,mimetypes
from pathlib import Path
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[4]
APP=Path.home()/'Applications/降噪助手.app'
RES=APP/'Contents/Resources'
OUT=Path(tempfile.mkdtemp(prefix='denoise-security-check-'))
results=[]
def record(name,status,detail):
 results.append(dict(name=name,status=status,detail=detail))
 print(name,status,detail,flush=True)
env=dict(globals())
env.update(Callable=typing.Callable,ProcessError=type('ProcessError',(RuntimeError,),{}))
tree=ast.parse((ROOT/'denoise_assistant.py').read_text())
wanted=['unique_output_path','cleanup_cache','_download_direct_media','download_media_link','_download_platform_media','run_command','_prepare_wav']
nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in wanted]
method=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='DenoiseAssistant')
nodes += [x for x in method.body if isinstance(x,ast.FunctionDef) and x.name=='_process_resolve_timeline']
exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])),str(ROOT/'denoise_assistant.py'),'exec'),env)
env['MEDIA_EXTS']={'.wav','.mp4','.mkv','.m4a','.mp3'}
lua=(ROOT/'resolve_integration/降噪助手.lua').read_text()
L=C.CDLL('/Applications/DaVinci Resolve/DaVinci Resolve.app/Contents/Libraries/Fusion/libluajit-5.1.2.dylib')
L.luaL_newstate.restype=C.c_void_p
L.luaL_openlibs.argtypes=[C.c_void_p]
L.luaL_loadstring.argtypes=[C.c_void_p,C.c_char_p]
L.lua_pcall.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_int]
L.lua_tolstring.argtypes=[C.c_void_p,C.c_int,C.c_void_p];L.lua_tolstring.restype=C.c_char_p
L.lua_close.argtypes=[C.c_void_p]
def lua_check(code):
 s=L.luaL_newstate()
 try:
  L.luaL_openlibs(s)
  if L.luaL_loadstring(s,code.encode()) or L.lua_pcall(s,0,0,0):
   raise AssertionError(L.lua_tolstring(s,-1,None))
 finally:L.lua_close(s)
# Confirm evaluator semantics without file, shell, network, Resolve objects, or real mailbox.
fn=lua[lua.index('local function read_request()'):lua.index('local owner =')]
lua_check("""local REQUEST_FILE='isolated'
local function read_text(_) return 'AUDIT_MARKER=(AUDIT_MARKER or 0)+1;return {id="same"}' end
"""+fn+"""
assert(read_request().id=='same')
assert(read_request().id=='same')
assert(AUDIT_MARKER==2)
""")
record('S01 Lua executable mailbox','CONFIRMED_RISK','Exact read_request evaluates a harmless global mutation twice despite identical id. Isolated Lua state only.')
# Serialize malicious values then decode in isolated Lua, validating non-injection.
rtree=ast.parse((ROOT/'resolve_bridge.py').read_text())
scope=dict(sys=sys,Path=Path)
exec(compile(ast.fix_missing_locations(ast.Module(body=[x for x in rtree.body if isinstance(x,ast.FunctionDef) and x.name in ['_lua_quote','_lua_value','_restore_lua_bytes']],type_ignores=[])),'resolve_bridge.py','exec'),scope)
value='引号"; AUDIT_INJECTED=true; --\\\n\x00'
quote=scope['_lua_quote'](value)
lua_check('local x='+quote+'; assert(AUDIT_INJECTED==nil);assert(x=='+quote+')')
record('S02 Lua parameter escaping','PASS','UTF-8, quotes, backslash, newline and NUL stay inside serialized Lua string.')
try:scope['_lua_value']({'x]; dangerous()':1})
except TypeError:record('S03 table key validation','PASS','Non-identifier table key rejected.')
else:raise AssertionError
with tempfile.TemporaryDirectory(prefix='denoise-audit-') as temp:
 t=Path(temp)
 env['APP_DATA_DIR']=t/'data'; env['APP_CACHE_DIR']=t/'cache'
 env['_cache_folder']=lambda:env['APP_CACHE_DIR']
 c=t/'cache/DaVinciResolve';c.mkdir(parents=True)
 old=c/'old.wav';old.write_text('old');os.utime(old,(0,0))
 recent=c/'recent.wav';recent.write_text('recent')
 retained=t/'cache/Retained/keep.wav';retained.parent.mkdir();retained.write_text('keep');os.utime(retained,(0,0))
 ext=t/'outside';ext.mkdir();victim=ext/'keep.wav';victim.write_text('external');os.utime(victim,(0,0))
 (c/'direct-link.wav').symlink_to(victim)
 n,_=env['cleanup_cache']()
 assert n==1 and victim.exists() and retained.exists() and recent.exists()
 record('S04 normal cache retention','PASS','Only expired work WAV removed; recent, Retained and directly linked target kept.')
 # An ancestor symlink bypasses the check on DaVinciResolve itself.
 env['APP_CACHE_DIR']=t/'linked-cache'
 external_root=t/'external-cache';external_work=external_root/'DaVinciResolve';external_work.mkdir(parents=True)
 escaped=external_work/'external.wav';escaped.write_text('test only');os.utime(escaped,(0,0))
 env['APP_CACHE_DIR'].symlink_to(external_root,target_is_directory=True)
 n,_=env['cleanup_cache']()
 assert n==1 and not escaped.exists()
 record('S05 ancestor symlink cache','CONFIRMED_RISK','Cache root symlink caused deletion outside lexical cache root. Temporary dummy file only.')
 # Response supplies an audio file outside requested export job folder.
 env['APP_CACHE_DIR']=t/'job-cache'
 audio=t/'not-in-job.wav'
 with wave.open(str(audio),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(48000);f.writeframes(b'\x01\x00'*2*100)
 payload={'filePath':str(audio),'clips':[{'startFrame':0,'durationFrames':1}],'markIn':0,'frameRate':24}
 bridge=types.SimpleNamespace(request=Mock(side_effect=[payload,{'trackIndex':2}]))
 obj=types.SimpleNamespace(resolve_bridge=bridge,output_queue=queue.Queue())
 env['_extract_resolve_segments']=lambda *a:([t/'segment.wav'],[{'startFrame':0,'durationFrames':1}])
 def process(_src,dests,_settings):
  for dest in dests:
   with wave.open(str(dest),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(48000);f.writeframes(b'\x01\x00'*200)
 env['process_audio_files']=process
 env['_process_resolve_timeline'](obj,1,False,{'timelineId':'test','projectId':'test'},{})
 assert not audio.exists()
 record('S06 response path deletion','CONFIRMED_RISK','Forged ExportAudio result caused unlink of dummy WAV outside requested cache job; no real mailbox used.')
 # Mock network and file naming only, no connections.
 folder=t/'downloads';folder.mkdir()
 env['_download_folder']=lambda:folder
 msg=email.message.Message();msg['Content-Type']='audio/wav';msg['Content-Disposition']='attachment; filename="../../escape.wav"';msg['Content-Length']='4'
 class Response(io.BytesIO):
  headers=msg
  def geturl(self):return 'https://audit.invalid/a.wav'
  def __enter__(self):return self
  def __exit__(self,*args):self.close()
 seen=[]
 def urlopen(req,**kw):
  seen.append(req.full_url);return Response(b'RIFF')
 with patch('urllib.request.urlopen',urlopen):
  p=env['_download_direct_media']('https://audit.invalid/a.wav',lambda *a:None)
  assert p.parent==folder and p.name=='escape_下载.wav'
 record('S07 download traversal filename','PASS','../../escape.wav sanitized to basename within temporary download folder.')
 env['_url_is_direct_media']=lambda u:True
 env['_check_download']=lambda *a:None
 with patch('urllib.request.urlopen',urlopen):
  p=env['download_media_link']('http://127.0.0.1/private.wav',{},lambda *a:None)
 assert seen[-1]=='http://127.0.0.1/private.wav'
 record('S08 private URL boundary','CONFIRMED_RISK','Loopback HTTP URL reached mocked transport; no real network request performed.')
 for u in ['file:///etc/passwd','gopher://127.0.0.1/x','javascript:alert(1)']:
  try:env['download_media_link'](u,{},lambda *a:None)
  except env['ProcessError']:pass
  else:raise AssertionError(u)
 record('S09 URL scheme validation','PASS','file, gopher and javascript rejected before transport.')
 # Capture actual process argument arrays without launching media tools.
 calls=[]
 env['ffmpeg_path']=lambda _: '/tmp/ffmpeg'
 env['run_command']=lambda args,**kw:calls.append(args)
 env['_prepare_wav'](t/'音频;$(touch injected).wav',t/'out.wav','/tmp/ffmpeg')
 assert len(calls)==1 and str(t/'音频;$(touch injected).wav') in calls[0]
 record('S10 media argv boundary','PASS','Metacharacter filename remains one argument; no subprocess was launched.')
 # General runner captures shell default rather than applying an actual shell.
 fake=Mock(return_value=types.SimpleNamespace(returncode=0,stdout='',stderr=''))
 with patch('subprocess.run',fake):
  # Reload original AST runner as it was replaced above.
  n=next(x for x in nodes if x.name=='run_command')
  exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),n],type_ignores=[])),'runner','exec'),env)
  env['run_command'](['/tmp/ffmpeg','x;echo malicious'])
  assert fake.call_args.args[0]==['/tmp/ffmpeg','x;echo malicious'] and not fake.call_args.kwargs.get('shell',False)
 record('S11 subprocess shell boundary','PASS','Actual run_command uses argument array and shell=False default.')
 # Restore direct downloader name race against a temporary dummy file.
 symlink_victim=t/'race-victim.txt';symlink_victim.write_text('keep')
 original_unique=env['unique_output_path']
 def racy(source,directory,suffix,extension=None):
  p=original_unique(source,directory,suffix,extension);p.symlink_to(symlink_victim);return p
 env['unique_output_path']=racy
 with patch('urllib.request.urlopen',urlopen):
  env['_download_direct_media']('https://audit.invalid/a.wav',lambda *a:None)
 assert symlink_victim.read_bytes()==b'RIFF'
 env['unique_output_path']=original_unique
 msg.replace_header('Content-Disposition','attachment; filename="dangling.wav"')
 dangling_victim=t/'previously-missing.txt'
 (folder/'dangling_下载.wav').symlink_to(dangling_victim)
 with patch('urllib.request.urlopen',urlopen):
  env['_download_direct_media']('https://audit.invalid/a.wav',lambda *a:None)
 assert dangling_victim.read_bytes()==b'RIFF'
 record('S12 output TOCTOU and dangling link','CONFIRMED_RISK','Local race truncated a dummy target; preexisting dangling symlink created a dummy outside target without a race.')
# AST only, all first-party files compiled without executing startup logic.
for p in [ROOT/'denoise_assistant.py',ROOT/'resolve_bridge.py',ROOT/'launch_assistant.pyw',ROOT/'macos_resolve_agent.py']:
 compile(p.read_text(),str(p),'exec')
record('S13 first-party syntax','PASS','Four first-party Python files compile in memory. No GUI, startup hooks or installation executed.')
(OUT/'checks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
