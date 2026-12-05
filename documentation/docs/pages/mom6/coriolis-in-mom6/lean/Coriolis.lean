/-!
# Machine-checked claims for the Coriolis page (proof of concept)

Lean 4 core only (no Mathlib).  Everything is stated over an arbitrary
commutative ring `α`, so it holds for the reals and for exact rational
arithmetic.  Floating point is *not* a ring: there these hold to round-off.
-/
open Lean.Grind

section Continuous
variable {α : Type} [CommRing α]

/-- Claim 1.  Coriolis does no work.  With MOM6's sign convention
`du/dt = +f v`, `dv/dt = -f u`, the kinetic-energy tendency `u·u̇ + v·v̇` vanishes. -/
theorem coriolis_does_no_work (f u v : α) :
    u * (f * v) + v * (-(f * u)) = 0 := by grind

/-- Claim 2.  One forward-Euler step of the inertial oscillation
(`τ = f Δt`) multiplies kinetic energy by exactly `1 + τ²`: it always grows. -/
theorem forward_euler_gains_energy (τ u v : α) :
    (u + τ * v)^2 + (v - τ * u)^2 = (1 + τ^2) * (u^2 + v^2) := by grind

/-- Claim 3.  A trapezoidal (Crank–Nicolson) step, `a = f Δt / 2`,
conserves kinetic energy exactly, for any step size. -/
theorem trapezoidal_conserves_energy (a u v u' v' : α)
    (hu : u' - u = a * (v + v')) (hv : v' - v = -(a * (u + u'))) :
    u'^2 + v'^2 = u^2 + v^2 := by grind
end Continuous

/-! ## The C-grid: MOM6's `MOM_CoriolisAdv.F90`

Uniform periodic 8×8 grid (the size of the tiny ocean in §3), `dx = dy = 1`.  `q I J` lives at cell corners,
`uh I j` on east faces, `vh i J` on north faces — MOM6's index convention.
`CAu4 = 4·CAu` and `CAv4 = 4·CAv` avoid fractions. -/
section CGrid
variable {α : Type} [CommRing α]

abbrev Idx := Fin 8
def sum8 (g : Idx → α) : α := g 0 + g 1 + g 2 + g 3 + g 4 + g 5 + g 6 + g 7
def gridSum (g : Idx → Idx → α) : α := sum8 fun i => sum8 fun j => g i j

/-- `SADOURNY75_ENERGY`, lines 711–713 of MOM_CoriolisAdv.F90 (×4). -/
def CAu4_energy (q vh : Idx → Idx → α) (I j : Idx) : α :=
  q I j * (vh (I+1) j + vh I j) + q I (j-1) * (vh I (j-1) + vh (I+1) (j-1))

/-- `SADOURNY75_ENERGY`, lines 938–940 (×4). -/
def CAv4_energy (q uh : Idx → Idx → α) (i J : Idx) : α :=
  -(q (i-1) J * (uh (i-1) J + uh (i-1) (J+1)) + q i J * (uh i J + uh i (J+1)))

/-- `SADOURNY75_ENSTRO`, lines 718–719 (×8). -/
def CAu8_enstro (q vh : Idx → Idx → α) (I j : Idx) : α :=
  (q I j + q I (j-1)) * ((vh (I+1) j + vh I j) + (vh I (j-1) + vh (I+1) (j-1)))

/-- `SADOURNY75_ENSTRO`, lines 945–946 (×8). -/
def CAv8_enstro (q uh : Idx → Idx → α) (i J : Idx) : α :=
  -((q (i-1) J + q i J) * ((uh (i-1) J + uh (i-1) (J+1)) + (uh i J + uh i (J+1))))

/-- Domain-integrated kinetic-energy tendency due to the Coriolis term. -/
def keTendency (uh vh CAu CAv : Idx → Idx → α) : α :=
  gridSum fun i j => uh i j * CAu i j + vh i j * CAv i j

/-- Claim 4.  The contributions of one vorticity point cancel:
this is *why* the energy scheme conserves energy. -/
theorem corner_cancels (q uS uN vW vE : α) :
    q * (uS * (vW + vE) + uN * (vW + vE)) - q * (vW * (uS + uN) + vE * (uS + uN)) = 0 := by
  grind

/-- Claim 5.  `SADOURNY75_ENERGY`: Coriolis does no net work, for *any*
potential vorticity field `q` and *any* transports. -/
theorem sadourny_energy_conserves (q uh vh : Idx → Idx → α) :
    keTendency uh vh (CAu4_energy q vh) (CAv4_energy q uh) = 0 := by
  simp [keTendency, gridSum, sum8, CAu4_energy, CAv4_energy]
  grind

/-- Claim 6.  `SADOURNY75_ENSTRO` (the OM3 25 km choice) conserves energy
when `q` is uniform … -/
theorem sadourny_enstro_conserves_if_q_uniform (q₀ : α) (uh vh : Idx → Idx → α) :
    keTendency uh vh (CAu8_enstro (fun _ _ => q₀) vh) (CAv8_enstro (fun _ _ => q₀) uh) = 0 := by
  simp [keTendency, gridSum, sum8, CAu8_enstro, CAv8_enstro]
  grind
end CGrid

/-- Claim 7. … but not in general: an explicit integer counterexample. -/
theorem sadourny_enstro_does_not_conserve_energy :
    ∃ q uh vh : Idx → Idx → Int,
      keTendency uh vh (CAu8_enstro q vh) (CAv8_enstro q uh) ≠ 0 :=
  ⟨fun I J => if I = 0 ∧ J = 0 then 1 else 0,
   fun I j => if I = 0 ∧ j = 0 then 1 else 0,
   fun i J => if i = 0 ∧ J = 7 then 1 else 0, by decide⟩

#print axioms sadourny_energy_conserves
#print axioms sadourny_enstro_does_not_conserve_energy

/-! ## Potential enstrophy  Z = ½ Σ h_q q²

`dZ/dt = Σ [ q · dζ/dt − ½ q² · dh_q/dt ]`, with `dζ/dt` the curl of the
Coriolis accelerations and `dh_q/dt` the four-cell average of the layer
continuity equation.  Pressure and kinetic-energy gradients drop out of the
curl.  Both expressions below are scaled by 8. -/
section Enstrophy
variable {α : Type} [CommRing α]

/-- Thickness tendency of cell (i,j): minus the divergence of the transports. -/
def dh (uh vh : Idx → Idx → α) (i j : Idx) : α :=
  -((uh i j - uh (i-1) j) + (vh i j - vh i (j-1)))

/-- Sum of the thickness tendencies of the four cells around corner (I,J). -/
def sum4dh (uh vh : Idx → Idx → α) (I J : Idx) : α :=
  dh uh vh I J + dh uh vh (I+1) J + dh uh vh I (J+1) + dh uh vh (I+1) (J+1)

/-- Relative-vorticity tendency at corner (I,J): curl of the accelerations. -/
def curl (CAu CAv : Idx → Idx → α) (I J : Idx) : α :=
  (CAv (I+1) J - CAv I J) - (CAu I (J+1) - CAu I J)

/-- 8 · dZ/dt for `SADOURNY75_ENSTRO`. -/
def enstrophyTendency_enstro (q uh vh : Idx → Idx → α) : α :=
  gridSum fun I J => q I J * curl (CAu8_enstro q vh) (CAv8_enstro q uh) I J
                     - q I J * q I J * sum4dh uh vh I J

/-- 8 · dZ/dt for `SADOURNY75_ENERGY`. -/
def enstrophyTendency_energy (q uh vh : Idx → Idx → α) : α :=
  gridSum fun I J => 2 * (q I J * curl (CAu4_energy q vh) (CAv4_energy q uh) I J)
                     - q I J * q I J * sum4dh uh vh I J

/-- Claim 8.  `SADOURNY75_ENSTRO` conserves potential enstrophy, for any
potential vorticity and any transports. -/
theorem sadourny_enstro_conserves_enstrophy (q uh vh : Idx → Idx → α) :
    enstrophyTendency_enstro q uh vh = 0 := by
  simp [enstrophyTendency_enstro, gridSum, sum8, curl, sum4dh, dh, CAu8_enstro, CAv8_enstro]
  grind
end Enstrophy

/-- Claim 9.  `SADOURNY75_ENERGY` does not conserve potential enstrophy in general. -/
theorem sadourny_energy_does_not_conserve_enstrophy :
    ∃ q uh vh : Idx → Idx → Int, enstrophyTendency_energy q uh vh ≠ 0 :=
  ⟨fun I J => if I = 0 ∧ J = 0 then 1 else 0,
   fun I j => if I = 0 ∧ j = 0 then 1 else 0,
   fun i J => if i = 0 ∧ J = 1 then 1 else 0, by decide⟩

#print axioms sadourny_enstro_conserves_enstrophy
#print axioms sadourny_energy_does_not_conserve_enstrophy
