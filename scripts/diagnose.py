"""Read-only environment diagnosis without credentials or personal paths."""
import importlib.metadata
import json
import platform
import shutil
import subprocess
report={'system':platform.system(),'machine':platform.machine(),'python':platform.python_version()}
for name in ['mlx','mlx-audio','faster-whisper','pillow']:
    try:report[name]=importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:report[name]=None
for name in ['ffmpeg','ffprobe','uv','gh','gcloud','colab']:report[name+'_available']=shutil.which(name) is not None
if report['mlx']:
    import mlx.core as mx
    report['metal']=mx.metal.is_available()
report['ffmpeg_version']=subprocess.run(['ffmpeg','-version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
print(json.dumps(report,indent=2))
