'''if __name__ == "__main__" and __package__ is None:
    __package__ = "GIFtoPES.PIL10_wrapper"
'''
print("In module PIL10_wrapper __package__, __name__ ==", __package__, __name__)

import sys, pickle
from .PIL10 import Image
#from PIL import Image
import numpy as np

def main():
    filename = sys.argv[1]
    gif = Image.open(filename)
    gif.seek(0)
    hasAlpha = "transparency" in gif.info
    #out = Image.new('RGBA', (gif.width*gif.height, gif.n_frames))

    total_duration = 0
    durations = []
    for frame in range(0, gif.n_frames):
        gif.seek(frame)
        durations.append(gif.info['duration'])
        total_duration += gif.info['duration']

    divisor = np.gcd.reduce(durations)
    effective_frames = 0
    for d in range(0, len(durations)):
        new_duration = int(durations[d]/divisor)
        effective_frames += new_duration
        durations[d] = new_duration

    out = None
    print('info' + str(gif.info))
    #if 'transparency' in gif.info:
    out = Image.new('RGBA', (gif.width*gif.height, effective_frames), '#0009')#gif.info['transparency']
    #else:
    #    out = Image.new('RGB', (gif.width*gif.n_frames, gif.height), gif.info['background'])

    for frame in range(0, gif.n_frames):
        gif.seek(frame)
        img = gif.convert("RGBA")

        for d in range(0, durations[frame]):
            for y in range(0, gif.height):
                for x in range(0, gif.width):
                    px = img.getpixel((x,y))
                    out.putpixel((y*gif.width+x, frame+d), px)

    out.save(filename+'.uvscroll.png')

    gif_props = dict()
    gif_props['total_duration'] = total_duration
    gif_props['transparency'] = "transparency" in gif.info
    for p in ['width', 'height', 'n_frames']:
        gif_props[p] = getattr(gif, p)
    gif_props_file = open(filename+'.pkl', 'wb')
    pickle.dump(gif_props, gif_props_file)
    gif_props_file.close()