"""Clock-type gear profiles.  Wheels get pointed stamped teeth; pinion leaves are generated as the
true envelope of the wheel tooth rolling through the pinion blank, so the train really meshes."""
import numpy as np
M = 0.44                                     # module, from the tooth pitch in the photos
PROF = [(-.55, .27), (-.30, .25), (0, .225), (.15, .195), (.30, .14), (.40, .08), (.44, .03)]   # (radius-pitch, half width / circular pitch)
def wheel(N, ang=0., fat=0., add=0.):
    """Outline of an N-tooth wheel, one tooth centred on angle `ang` (radians, standard x-y sense)."""
    p = np.pi*M; R = N*M/2; P = []
    for k in range(N):
        a = ang+2*np.pi*k/N; h = [(R+d*(1 if d < 0 else 1)+(add if d > .35 else 0), (w*p+fat)/(R+d)) for d, w in PROF]
        P += [(r*np.cos(a-t), r*np.sin(a-t)) for r, t in h]+[(r*np.cos(a+t), r*np.sin(a+t)) for r, t in h[::-1]]
    return np.array(P)
def pinion(n, N, gap=0., clear=.04, tip=.44, bins=28):
    """n-leaf pinion meshing with an N-tooth wheel; one gap centred on angle `gap`."""
    C = (n+N)*M/2; W = wheel(N, np.pi, clear, .06); q = np.r_[W, W[:1]]; t = np.linspace(0, 1, 14, endpoint=False)[:, None, None]
    W = (q[:-1][None]*(1-t)+q[1:][None]*t).reshape(-1, 2); W = W[W[:, 0] < -(N*M/2)+4.5]
    th = np.linspace(0, np.pi/n, bins+1); r = np.full(bins+1, n*M/2+tip)
    for f in np.linspace(-3*np.pi/N, 3*np.pi/N, 721):
        c, s = np.cos(f), np.sin(f); X = W[:, 0]*c-W[:, 1]*s+C; Y = W[:, 0]*s+W[:, 1]*c; g = f*N/n; c, s = np.cos(g), np.sin(g); x = X*c-Y*s; y = X*s+Y*c
        rr = np.hypot(x, y); k = rr < n*M/2+tip+.02; a = np.arctan2(y[k], x[k]); a = np.abs((a+np.pi/n) % (2*np.pi/n)-np.pi/n); np.minimum.at(r, np.rint(a/(np.pi/n)*bins).astype(int), rr[k])
    # a = 0 is the gap centre (wheel tooth on the line of centres); leaf centre at pi/n
    A = np.r_[th, 2*np.pi/n-th[-2:0:-1]]; Rr = np.r_[r, r[-2:0:-1]]; return np.array([(R*np.cos(gap+2*np.pi*k/n+a), R*np.sin(gap+2*np.pi*k/n+a)) for k in range(n) for a, R in zip(A, Rr)])
