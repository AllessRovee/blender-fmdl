'''
Bootleg GIF parser meant for use in gif2pes and nothing else because much, much better solutions already exist
and I just needed something simple to test an improved(?) texture generation method
'''

from struct import *
import sys
import zlib

#Stolen from https://github.com/qalle2/pygif/blob/main/gifdec.py
def decode(data, palBits):
    # decode Lempel-Ziv-Welch (LZW) data (bytes)
    # palBits: palette bit depth in LZW encoding (2-8)
    # return: indexed image data (bytes)

    pos       = 0                 # byte position in LZW data
    bitPos    = 0                 # bit position within LZW data byte (0-7)
    codeLen   = palBits + 1       # current length of LZW codes, in bits (3-12)
    code      = 0                 # current LZW code (0-4095)
    prevCode  = None              # previous code for dictionary entry or None
    clearCode = 2 ** palBits      # LZW clear code
    endCode   = 2 ** palBits + 1  # LZW end code
    entry     = bytearray()       # reconstructed dictionary entry
    imageData = bytearray()       # decoded image data
    codeCount = 0                 # number of LZW codes read (statistics only)
    bitCount  = 0                 # number of LZW bits read (statistics only)

    # LZW dictionary: index = code, value = entry (reference to another code,
    # final byte)
    lzwDict = [(None, i) for i in range(2 ** palBits + 2)]

    while True:
        # get current LZW code (0-4095) from remaining data:
        # 1) get the 1-3 bytes that contain the code; equivalent to:
        # codeByteCnt = ceil((bitPos + codeLen) / 8)
        codeByteCnt = (bitPos + codeLen + 7) // 8
        if pos + codeByteCnt > len(data):
            sys.exit("Unexpected end of file.")
        codeBytes = data[pos:pos+codeByteCnt]
        # 2) convert the bytes into an integer (first byte = least significant)
        code = sum(b << (i * 8) for (i, b) in enumerate(codeBytes))
        # 3) delete previously-read bits from the end and unnecessary bits
        # from the beginning; equivalent to:
        # code = (code >> bitPos) % 2 ** codeLen
        code = (code >> bitPos) & ((1 << codeLen) - 1)

        # advance byte/bit position so the next code can be read correctly
        bitPos += codeLen
        pos += bitPos >> 3  # pos += bitPos // 8
        bitPos &= 0b111     # bitPos %= 8

        # update statistics
        codeCount += 1
        bitCount += codeLen

        if code == clearCode:
            # LZW clear code:
            # reset dict. & code length; don't add dict. entry with next code
            lzwDict = lzwDict[:2**palBits+2]
            codeLen = palBits + 1
            prevCode = None
        elif code == endCode:
            break
        elif code > len(lzwDict):
            sys.exit("Invalid LZW code.")
        else:
            # dictionary entry
            if prevCode is not None:
                # add new entry (previous code, first byte of current/previous
                # entry)
                suffixCode = code if code < len(lzwDict) else prevCode
                while suffixCode is not None:
                    (suffixCode, suffixByte) = lzwDict[suffixCode]
                lzwDict.append((prevCode, suffixByte))
                prevCode = None
            # reconstruct and store entry
            entry.clear()
            referredCode = code
            while referredCode is not None:
                (referredCode, byte) = lzwDict[referredCode]
                entry.append(byte)
            entry.reverse()
            imageData.extend(entry)
            # prepare to add a dictionary entry
            if len(lzwDict) < 2 ** 12:
                prevCode = code
            if len(lzwDict) == 2 ** codeLen and codeLen < 12:
                codeLen += 1

    return imageData

def parse(fn):
    gif = open(fn, 'r+b')
    gif.seek(6) #Skip GIF header
    w = unpack("<H", gif.read(2))[0] #Logical screen width
    h = unpack("<H", gif.read(2))[0] #Logical screen height
    flags = unpack("B", gif.read(1))[0] #Flags
    bci = unpack("B", gif.read(1))[0] #Background Colour Index
    par = unpack("B", gif.read(1))[0] #Pixel Aspect Ratio
    
    
    #This is big-endian for some reason
    gcte = flags >> 7 & 0b1 #Does Global Colour Table exist
    cres = flags >> 3 & 0b111 #Colour resolution
    sort = flags >> 2 & 0b1 #Sort flag
    gctsize = 3*(2**((flags & 0b111) + 1)) #Size of GCT, formula defined as 3*2^(value of gctsize flag + 1)

    print("GIF info:\nW: " + str(w) + "\nH: " + str(h) + "\nGCT: " + str(gcte) + "\nColour Resolution: "
    + str(cres) + "\nSort: " + str(sort) + "\nGCT Size: " + str(gctsize) + " (" + str(hex(gctsize)) + ")\nBCI: " + str(bci) + "\nPAR: " + str(par) + "\n")
    
    #If GCT exists process it and store the colour values in a table
    if(gcte == 1):
        gct = []
        for i in range(int(gctsize/3)):
            rgb = []
            rgb.append(unpack("B", gif.read(1))[0])
            rgb.append(unpack("B", gif.read(1))[0])
            rgb.append(unpack("B", gif.read(1))[0])
            gct.append(rgb)

    image = [] #Image represented as a list where the rows are GIF frames, columns are pixels
    lcts = [] #Store Local Colour Tables if they exist. This right here is why I hate GIF now. The human eye can only see 256 colours anyway
    tcf = 0 #Transparency flag, need to init here so it's accessible when needed later
    ti = 0 #Transparency index, need to init here so it's accessible when needed later
    duration = 0 #Track total GIF duration
    #Start image processing loop
    while(True):
        btype = unpack("B", gif.read(1))[0] #Block type
        if(btype == 0x21): #Extension block
            label = unpack("B", gif.read(1))[0] #Extension label
            if(label == 0xf9): #Graphics extension block
                size = unpack("B", gif.read(1))[0] #This is always 4, but inconsistent to what I've done before I'll read it anyway instead of hardcoding it
                eflags = unpack("B", gif.read(1))[0] #Extension flags
                delay = unpack("<H", gif.read(2))[0] * 10 #Frame delay, in milliseconds
                duration += delay
                ti = unpack("B", gif.read(1))[0] #Transparency index
                
                tcf = eflags & 0b1 #Transparency flag
                ui = eflags >> 1 & 0b1 #User Input flag
                disp = eflags >> 2 & 0b111 #Disposal method
                
                print("\nFrame definition:\nTransparent: " + str(tcf) + "\nUser Input: " + str(ui) + "\nDisposal: " + str(disp) + "\nDelay: " + str(delay) + "\nTransparency Index: " + str(ti) + "\n")
                gif.seek(1, 1) #Skip block terminator
            elif(label == 0xff): #Application extension block, almost always the Netscape 2.0 extension. Treated as always not almost always here until I come across a different application extension type
                #Netscape 2.0 extension
                gif.seek(16, 1) #We can (hopefully) safely skip the first 16 bytes since they mean nothing to us
                loops = unpack("<H", gif.read(2))[0] #Amount of times the gif will loop, 0 for infinite
                print("\nLoops: " + str(loops) + "\n")
                gif.seek(1, 1)
                
        elif(btype == 0x2c): #Image descriptor
            row = [] #Flatten the frame into a row for our image list
            print(str(hex(gif.tell())))
            lpos = unpack("<H", gif.read(2))[0] #Left position on the logical screen
            tpos = unpack("<H", gif.read(2))[0] #Top position on the logical screen
            iw = unpack("<H", gif.read(2))[0] #Image width
            ih = unpack("<H", gif.read(2))[0] #Image height
            iflags = unpack("B", gif.read(1))[0] #Flags
            
            lctsize = 3*(2**((iflags & 0b111) + 1)) #Local Color Table size
            isort = iflags >> 5 & 0b1 #Wheter LCT is sorted
            ilace = iflags >> 6 & 0b1 #Whether image is Interlaced
            lcte = iflags >> 7 & 0b1 #Wheter Local Color Table exists
            print("\nImage definition:\nPosition: " + str(lpos) + "," + str(tpos) + "\nDimensions: " + str(iw) + "x" + str(ih) + "\nLCT: " + str(lcte) + "\nInterlaced " + str(ilace) + "\nSorted: " + str(isort) + "\nLCT Size: " + str(lctsize) + " (" + str(hex(lctsize)) + ")\n")
            
            #Process Local Colour Table if it exists. This is just the same as GCT but evil
            if(lcte == 1):
                lct = []
                for i in range(int(lctsize/3)):
                    rgb = []
                    rgb.append(unpack("B", gif.read(1))[0])
                    rgb.append(unpack("B", gif.read(1))[0])
                    rgb.append(unpack("B", gif.read(1))[0])
                    lct.append(rgb)
                lcts.append(lct)
            else:
                lcts.append(0)
            
            csize = unpack("B", gif.read(1))[0] #LZW minimum code size
            idat = b'' #Initialize frame data storage variable
            j = 0 #Debugging, this keeps track of amount of blen blocks that wouldn't otherwise be reflected in data length
            while(True):
                blen = unpack("B", gif.read(1))[0] #Length of image data in next block
                if(blen == 0): #Break on block terminator
                    break
                idat += gif.read(blen) #Append block data to frame data
                j += 1 #Increment for every blen found
            print(hex(len(idat) + j)) #Debugging, print data length + j which is amount of blens encountered
            dcdat = decode(idat, csize) #Decoded LZW data
            for pixel in dcdat: #Process decoded data one pixel at a time
                row.append(pixel) #Store pixels in row
            image.append(row) #Append frame to image
        
        elif(btype == 0x3b): #Break on GIF file end
            break
    
    #TODO: This turns into a lot of data real quick for larger and/or longer GIFs.
    #If this project ends up being viable and worth maintaining see if a checksum of strrepr would be worth using instead
    #Otherwise smarter storage is needed to lessen performance impact the longer the script runs
    #Same applies to above, all storage methods should be improved
    comp = [] #One final row to add to image[], used for comparing pixels to see if they really need a separate space in the texture
    for i in range(len(image[0])): #Iterate over pixels first
        strrepr = "" #String representation of the lifespan of a pixel
        for j in range(len(image)): #Then iterate over frames, this results in us observing a single pixel for the duration of the animation at a time
            strrepr += str(image[j][i]) #Append the pixel's state in current frame to the string representation
        comp.append(strrepr) #Once done with a pixel append its string representation into the comparison list

    image.append(comp)
    dupes = {} #Store the pixels with strrepr as key, x-axis location in UVScroll texture as value
    dupemap = {} #Then also store a different dict, this time with x-axis location as key and the x-axis location of where the original of this pile of dupes is as value
                 #Basically, first instance found was pixel 10, another instance found as pixel 120, dict entry would be 120:10
    for j in range(len(image[0])):
        if not(image[-1][j] in dupes):
            dupes[image[-1][j]] = j
            dupemap[j] = j
        else:
            dupemap[j] = dupes[image[-1][j]]
            
    #fw, fh = makepng(gct, image, fn + ".uvscroll.png")
            
    #Smaller bits of data that need to be passed on can be stored here
    #TODO: tcf and ti are PER FRAME, this treats them as PER GIF, it's worked so far and doing it better would require a frame-level storage variable which sucks, but do this better
    details = [w, h, duration, tcf, ti]

    #There's got to be superfluous data here. TODO would be to clean this up a lot
    gif_props = [gct, image, dupes, details, dupemap, fn, lcts]
    return gif_props
            
def main():
    parse(sys.argv[1])
    
if __name__ == '__main__':
    main()