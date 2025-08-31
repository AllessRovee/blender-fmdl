'''if __name__ == "__main__" and __package__ is None:
    __package__ = "GIFtoPES.PIL10_wrapper"
'''
print("In module PIL10_wrapper __package__, __name__ ==", __package__, __name__)
import traceback
try:
    import sys, pickle
    from .PIL10 import Image
    from math import gcd
    #from PIL import Image

    def eprint(*args, **kwargs):
        print(*args, file=sys.stderr, **kwargs)

    filename = sys.argv[1]

    gif = None
    try:
        gif = Image.open(filename)
    except FileNotFoundError:
        eprint('File: at "'+filename+'" was not found!')
        raise FileNotFoundError
    except IsADirectoryError:
        eprint('"'+filename+'" is a directory, not a file!')
        raise IsADirectoryError
    except PermissionError:
        eprint('Permission error when trying to open "'+filename+'"')
        raise PermissionError
    except:
        eprint('Unable to open file at "'+filename+'"')
        raise RuntimeError

    gif.seek(0)
    hasAlpha = "transparency" in gif.info
    #out = Image.new('RGBA', (gif.width*gif.height, gif.n_frames))
    
    total_duration = 0
    durations = []
    for frame in range(0, gif.n_frames):
        gif.seek(frame)
        durations.append(gif.info['duration'])
        total_duration += gif.info['duration']

    divisor = gcd(*durations)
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

    outname = filename+'.uvscroll.png'
    try:
        out.save(outname)
    except FileNotFoundError:
        eprint('File: at "'+outname+'" was not found!')
        raise FileNotFoundError
    except FileExistsError:
        eprint('File: at "'+outname+'" already exists!')
    except IsADirectoryError:
        eprint('"'+outname+'" is a directory, not a file!')
        raise IsADirectoryError
    except PermissionError:
        eprint('Permission error when trying to save "'+outname+'"')
        raise PermissionError
    except:
        eprint('Unable to save file at "'+outname+'"')
        raise RuntimeError

    gif_props = dict()
    gif_props['total_duration'] = float(total_duration)/1000
    gif_props['transparency'] = "transparency" in gif.info
    gif_props['texture_width'] = gif.width*gif.height
    gif_props['texture_height'] = effective_frames

    for p in ['width', 'height', 'n_frames']:
        gif_props[p] = getattr(gif, p)

    pklname = filename+'.pkl'
    gif_props_file = None
    try:
        gif_props_file = open(pklname, 'wb')
    except FileNotFoundError:
        eprint('File: at "'+pklname+'" was not found!')
        raise FileNotFoundError
    except FileExistsError:
        eprint('File: at "'+pklname+'" already exists!')
        raise FileExistsError
    except IsADirectoryError:
        eprint('"'+pklname+'" is a directory, not a file!')
        raise IsADirectoryError
    except PermissionError:
        eprint('Permission error when trying to open "'+pklname+'"')
        raise PermissionError
    except:
        eprint('Unable to save file at "'+pklname+'"')
        raise RuntimeError

    pickle.dump(gif_props, gif_props_file)
    gif_props_file.close()
except Exception:
    eprint(traceback.format_exc())