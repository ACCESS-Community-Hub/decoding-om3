"""Minimal C-grid shallow-water model using the same Coriolis stencils as
MOM6's MOM_CoriolisAdv.F90 (SADOURNY75_ENERGY / SADOURNY75_ENSTRO).
Index convention as in MOM6: q[I,J] at NE corner of cell (i,j);
u[I,j] on east face; v[i,J] on north face. Doubly periodic, dx=dy=d."""
import numpy as np
E_, W_, N_, S_ = (lambda a: np.roll(a,-1,0)), (lambda a: np.roll(a,1,0)), (lambda a: np.roll(a,-1,1)), (lambda a: np.roll(a,1,1))

def coriolis(q, uh, vh, scheme):
    if scheme == "SADOURNY75_ENERGY":      # lines 711-713, 938-940
        CAu = 0.25*(q*(E_(vh)+vh) + S_(q)*(S_(vh)+S_(E_(vh))))
        CAv = -0.25*(W_(q)*(W_(uh)+W_(N_(uh))) + q*(uh+N_(uh)))
    elif scheme == "SADOURNY75_ENSTRO":    # lines 718-719, 945-946
        CAu = 0.125*(q+S_(q))*((E_(vh)+vh)+(S_(vh)+S_(E_(vh))))
        CAv = -0.125*(W_(q)+q)*((W_(uh)+W_(N_(uh)))+(uh+N_(uh)))
    return CAu, CAv

def tendencies(u, v, h, f, g, d, scheme):
    hu = 0.5*(h+E_(h)); hv = 0.5*(h+N_(h))
    uh, vh = hu*u, hv*v                                   # transports (per unit width)
    hq = 0.25*(h+E_(h)+N_(h)+N_(E_(h)))
    zeta = ((E_(v)-v) - (N_(u)-u))/d
    q = (f+zeta)/hq                                       # potential vorticity at corners
    CAu, CAv = coriolis(q, uh, vh, scheme)
    B = g*h + 0.25*(u**2+W_(u)**2+v**2+S_(v)**2)          # Bernoulli function at h points
    du = CAu - (E_(B)-B)/d
    dv = CAv - (N_(B)-B)/d
    dh = -((uh-W_(uh)) + (vh-S_(vh)))/d
    return du, dv, dh

def step_rk3(u, v, h, dt, *a):                            # SSP-RK3
    k = tendencies(u, v, h, *a); u1,v1,h1 = u+dt*k[0], v+dt*k[1], h+dt*k[2]
    k = tendencies(u1,v1,h1,*a); u2,v2,h2 = .75*u+.25*(u1+dt*k[0]), .75*v+.25*(v1+dt*k[1]), .75*h+.25*(h1+dt*k[2])
    k = tendencies(u2,v2,h2,*a); return u/3+2/3*(u2+dt*k[0]), v/3+2/3*(v2+dt*k[1]), h/3+2/3*(h2+dt*k[2])
