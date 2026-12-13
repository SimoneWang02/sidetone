import os
for root,_,files in os.walk(os.path.expanduser("~/sw-voice-lab")):
    for f in files:
        fd=os.open(os.path.join(root,f),os.O_RDONLY); os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED); os.close(fd)
