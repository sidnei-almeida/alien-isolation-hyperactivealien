import hashlib
def sg(s):
    h=hashlib.sha1(s.encode()).digest()
    arr=b''.join(h[i:i+4][::-1] for i in range(0,16,4))
    return hashlib.sha1(arr.hex().upper().encode()).digest()[:4]  # file byte order
