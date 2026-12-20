import subprocess,sys,numpy as np
from faster_whisper import WhisperModel
model=WhisperModel('/root/.cache/ast-asr/faster-whisper-small',device='cpu',compute_type='int8',cpu_threads=1,local_files_only=True)
raw=subprocess.check_output(['/root/.local/bin/ffmpeg','-v','error','-protocol_whitelist','pipe','-f','ogg','-i','pipe:0','-t','121','-ar','16000','-ac','1','-f','f32le','pipe:1'],input=sys.stdin.buffer.read(),timeout=20)
segments,_=model.transcribe(np.frombuffer(raw,dtype='<f4').copy(),beam_size=2,vad_filter=True,condition_on_previous_text=False)
print(' '.join(s.text.strip() for s in segments if s.no_speech_prob<0.7).strip())
