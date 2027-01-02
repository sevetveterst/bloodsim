"""Render a silent 40-second orbit from the same 81 frames. Requires OpenCV and ffmpeg."""
import math
from pathlib import Path
import subprocess
import sys
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
root = Path(sys.argv[1])
w,h = 1280, 960
fps = 24
stride = fps//2
palette = np.linspace(0, 1, 256)
colors = np.array([np.interp(palette, [0,.24,.50,.75,1], col)
                   for col in ([78,118,123,46,26],[28,49,128,141,115],[7,10,26,125,240])], np.uint8).T
y,x = np.ogrid[-1:1:complex(h),-1:1:complex(w)]
bg = np.clip(1.-(x*x+y*y),0,1)
background = np.uint8(bg[:,:,None]*[17,10,4]+[15,7,3])
del bg
corners = np.array([[(j>>k&1)-.5 for k in range(3)] for j in range(8)])
def load(i):
    raw = np.fromfile(root/f'F_{i:03}.bin',dtype='<u2').reshape(1000000,4)
    a = raw.T.copy().astype(np.float32)
    a[:3] /= 65535
    a[3] = np.log2(1+a[3])
    return a


def render(p,k):
    yaw = -.83+1.24*k/80
    pitch = .29+.09*math.sin(math.pi*k/80)
    a,b,c,d = math.cos(pitch),math.sin(pitch),math.cos(yaw),math.sin(yaw)
    side = 502.
    def project(x,y,z):
        return w*.5+side*(c*x+d*z),h*.5+side*(b*(c*z-d*x)-a*y)
    x,y,z = p[:3]-.5
    u,v = project(x,y,z)
    idx = v.astype(np.int32)*w+u.astype(np.int32)
    col = colors[np.uint8(np.minimum(p[3]*19.6,255))]
    light = np.empty((h,w,3),np.float32)
    for j in range(3):
        light[:,:,j] = np.bincount(idx,weights=col[:,j],minlength=h*w).reshape(h,w)
    light = .55*light+.34*cv.GaussianBlur(light,(5,5),.95)
    halo = cv.GaussianBlur(cv.resize(light,(w//4,h//4),interpolation=cv.INTER_AREA),(11,11),2)
    light += .11*cv.resize(halo,(w,h))
    image = cv.add(background,np.uint8(252*light/(light+290)))
    pts = np.int32(np.array(project(*corners.T)).T)
    for i in range(8):
        for bit in (1,2,4):
            if not (i&bit):
                cv.line(image,pts[i],pts[i+bit],(125,94,58),1,cv.LINE_AA)
    def text(t,pos,sz=.59,color=(238,229,213)):
        cv.putText(image,t,pos,cv.FONT_HERSHEY_SIMPLEX,sz,color,1,cv.LINE_AA)
    mint = (212,228,124)
    text('BLOODSIM   /   3D',(42,47),.71,mint)
    text('16 000 000 particles    /    50 Mpc',(42,78),.54)
    text(f'STEP  {int(k):02d} / 80',(1050,47),.63)
    text(f'a = {0.02*50**(k/64):.3f}',(1050,78),.54)
    cv.line(image,(42,904),(1238,904),(77,60,45),2)
    mark = int(42+1196*k/80)
    cv.line(image,(42,904),(mark,904),mint,3)
    cv.circle(image,(mark,904),5,mint,-1,cv.LINE_AA)
    text('a = 1',(977,933),.47)
    cv.line(image,(999,894),(999,911),mint)
    return image


def main():
    encoder = subprocess.Popen(['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24',
        '-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-vcodec','libx264','-threads','4',
        '-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',
        str(root/'Evolution.mp4')],stdin=subprocess.PIPE)
    left = load(0)
    try:
        for i in range(80):
            right = load(i+1)
            delta = right-left
            delta[:3] -= np.rint(delta[:3])
            for j in range(stride):
                t = j/stride
                p = left+t*delta
                p[:3] -= np.floor(p[:3])
                encoder.stdin.write(render(p,i+t).tobytes())
            left = right
        final = render(left,80).tobytes()
        for _ in range(fps):
            encoder.stdin.write(final)
    finally:
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    main()
