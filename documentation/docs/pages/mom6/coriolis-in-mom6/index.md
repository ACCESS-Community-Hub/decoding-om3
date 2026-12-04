---
title: Coriolis in MOM6
render_macros: false   # the Lean and Fortran listings contain {{ and {%
---

# Coriolis in MOM6: average first, ask questions later? A hierarchy of toys, from a tiny ocean to the planet.

--8<-- "assets/coriolis-in-mom6/style.html"

<div class="k">Work in progress · decoding-om3 · From Theory to MOM6</div>

How MOM6 turns the Coriolis force, together with the flow's own spin, into arithmetic on its grid. What the `CORIOLIS_SCHEME` setting changes, and what it leaves to other settings. What ACCESS-OM3 uses today. And experiments that show where the choice matters.
{: .lede }

??? note "How to read this page"

    It builds up in layers, and each layer is checked a different way.
    
    1. **Explain** ([§1](#sec1)–3). The Coriolis term in the equations, how MOM6 places it on its grid, the three things the real ocean keeps (energy, potential vorticity, enstrophy), and how each `CORIOLIS_SCHEME` option trades them off. Checked against the pinned MOM6 source line by line, and the key algebra by a machine-checked proof.
    2. **Check today's set-up** ([§3](#sec3)). What ACCESS-OM3 actually uses, read from its configuration files.
    3. **Confirm in the real model** (later in [§3](#sec3)). A tiny 8 × 8 ocean, run for one step with the released ACCESS-OM3 executable, where every number can be worked by hand. This shows the formulas on the page are what the compiled code computes.
    4. **Test in idealised oceans** ([§4](#sec4)–5). Small experiments, first with known answers, then a turbulent jet, run once per scheme to see whether the choice matters and where.
    5. **Scale up** ([§6](#sec6)). The same choice in oceans with eddies: first an idealised 0.25° basin, then realistic ACCESS-OM3 configurations, to see whether it matters once the model has been spun up.
    
    **Going deeper.** Each badge links to how that claim was checked ([Appendix D](#checks)). [§7](#sec7) lists the runs, [§8](#sec8) every check in one table, [Appendix A](#appA) what “run” means here, and [Appendix B](#appB) the scripts and their output.
    
    Each badge carries the number of the check behind it (see [§8](#sec8)). Green is done, purple is waiting on a run, amber is waiting on a reference. **Select any badge** to jump to exactly how that claim was checked, and its limits; the entry links back. [Appendix A](#appA) says what “run” means; [Appendix B](#appB) has the scripts.
    {: .src }
    
    So far: <span class="b ok">24 checks done</span><span class="b ph">8 waiting on model runs</span><span class="b wn">5 waiting on references</span>
    {: .tally }
    
    **The checks:** <a class="b ok" href="#chk-0" id="b-0">✔ 1 · Lean proof</a><a class="b ok" href="#chk-1" id="b-1">✔ 2a · run from source text</a><a class="b ok" href="#chk-2" id="b-2">✔ 2b · compiled code</a><a class="b ok" href="#chk-3" id="b-3">✔ 3 · pinned source</a><a class="b ph" href="#chk-4" id="b-4">◻ 4 · model run</a><a class="b ph" href="#chk-5" id="b-5">◻ 5 · exact solution</a><a class="b wn" href="#chk-6" id="b-6">✎ 6 · literature</a>
    {: .badgerow }

## 1 · From the equations to the grid { #sec1 }

The [Coriolis notes](../coriolis-term.md) end with the two horizontal momentum equations, after the traditional approximation:

$$
\frac{Du}{Dt}-f\,v=\dots\qquad\qquad\frac{Dv}{Dt}+f\,u=\dots
$$

Here \(u\) is the eastward velocity, \(v\) the northward velocity and \(f\) the Coriolis parameter. This page picks up from there and asks how MOM6 turns the two terms \(-fv\) and \(+fu\) into numbers on a grid.

Notice what each equation needs. The equation for \(u\) contains \(v\), and the equation for \(v\) contains \(u\). On paper that causes no difficulty, because both are known at every point.

On MOM6's grid it does. The model stores \(u\) on the east face of each cell and \(v\) on the north face, so there is no value of \(v\) at the place where the \(u\)-equation is solved. The model has to estimate it from the four nearest \(v\)-points (the blue arrows below).

There is more than one sensible way to make that estimate. Each way is a *scheme*. They all give the right answer on a fine enough grid. They differ in what they get wrong on a real one.

--8<-- "assets/coriolis-in-mom6/01_sec1_figt.html"

Drawn in TikZ. Labels are the variable names used in the MOM6 source.
{: .src }

### Reading the diagram against the code

Everything in this picture is a variable in the subroutine `CorAdCalc` ([declared here](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L140-L152)). The two grey boxes are neighbouring grid cells, \((i,j)\) on the left and \((i+1,j)\) on the right.

| In the picture | In the code | What it is | Where it lives |
|---|---|---|---|
| red arrow | `CAu(I,j,k)` | the acceleration of \(u\) from Coriolis and momentum advection. This is what the routine is working out. | east face of cell \((i,j)\), where \(u\) is stored |
| blue arrows | `vh(i,J,k)` | northward transport: \(v\) × layer thickness × face width, the volume of water crossing the face each second | north faces of cells, where \(v\) is stored |
| open triangles | – | v-points, where \(v\) and its transport are stored | middle of the north and south faces |
| dark square | – | the u-point, where \(u\) is stored and the Coriolis term is wanted | middle of the east face |
| gold dots | `q(I,J)` | potential vorticity, \((f+\zeta)/h\), [computed here](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L525-L532) | cell corners |
| grey \(h\) | `h(i,j,k)` | layer thickness | cell centres |

**How to read the indices.** MOM6 uses the case of the letter to say where a quantity sits. Lower-case `i`, `j` mean the cell centre. Upper-case `I` means half a cell further east; upper-case `J` means half a cell further north. So:

- `CAu(I,j)`: shifted east only, so the east face.
- `vh(i,J)`: shifted north only, so the north face. `vh(i,J-1)` is the south face of the same cell.
- `q(I,J)`: shifted both ways, so the north-east corner. `q(I,J-1)` is the south-east corner.

Fortran itself ignores case, so to the compiler `I` and `i` are the same number. The capitals are a convention for the human reader. The last index `k` is the layer, and `G%IdxCu(I,j)`, which appears in the code below, is simply \(1/\Delta x\) at the \(u\)-point.

The dashed boxes group each corner with the two transports on either side of it. Those groupings are exactly what the simplest scheme, `SADOURNY75_ENERGY`, multiplies together:

<pre><code><span class="ku">CAu(I,j,k)</span> = 0.25 &#42; &#38;&#10;  ((<span class="kq">q(I,J)</span> &#42; (<span class="kv">vh(i+1,J,k)</span> + <span class="kv">vh(i,J,k)</span>)) + &#38;&#10;   (<span class="kq">q(I,J-1)</span> &#42; (<span class="kv">vh(i,J-1,k)</span> + <span class="kv">vh(i+1,J-1,k)</span>))) &#42; G%IdxCu(I,j)</code></pre>

MOM_CoriolisAdv.F90 at the pinned commit, lines 711–713
{: .src }

The first product is the top dashed box, the second the bottom one, and `G%IdxCu` is the \(1/\Delta x\) above. This is one scheme; [§3](#sec3) shows the other simple way to combine the same pieces.

One more ingredient. A water column feels Earth's spin \(f\) plus its own spin relative to the Earth, the **relative vorticity** \(\zeta=\partial v/\partial x-\partial u/\partial y\) (\(f\) is called the planetary vorticity). Like \(q\) below, \(\zeta\) lives at the cell corners. MOM6 handles both together and divides by the column's thickness \(h\). That combined quantity lives at the cell corners (gold):

$$
q=\frac{f+\zeta}{h}
$$

The force on \(u\) is then \(q\) times the northward transport \(vh\).

Because \(\zeta\) is in \(q\), this one term is the Coriolis force *and* part of the way the flow carries its own momentum around (the model's output `CAu` holds both, plus a kinetic-energy part). `CORIOLIS_SCHEME` decides how this term is averaged on the grid in each layer; two other settings also shape the final force, as [§3](#sec3) explains.

## 2 · Three things the real ocean keeps, and a grid might not { #sec2 }

### Energy: Coriolis steers, it never pushes

Picture a hand pressing on the side of a rolling ball, always at right angles to its motion. The ball curves, but never speeds up or slows down. That is the Coriolis force.

On the grid, the force at each point is built from averages of neighbouring values, so it is no longer exactly at right angles to the flow there. A scheme is called *energy conserving* if the work done by its Coriolis term, added up over the whole domain, is still exactly zero. If it is not, the model's kinetic energy drifts up or down with no physical cause.

### Potential vorticity: the skater rule

A spinning skater who pulls her arms in spins faster. A column of water squashed as it crosses a ridge, or stretched as it leaves, must change its spin in the same way. The quantity \(q\) above is what each column keeps as it moves, when nothing forces or rubs it.

### Potential enstrophy: how streaky the spin is

Stir cream into coffee. The big swirl persists while the cream is drawn into finer and finer streaks. Ocean eddies do the same to \(q\): the motion stays large, the streaks keep thinning.

Enstrophy puts a number on that streakiness. Take each column's \(q\), square it so that spin either way counts, weight it by the column's thickness \(h\) (how much water carries that \(q\)), and add it up over the whole ocean. Written out:

$$
Z=\tfrac12\int h\,q^2\,dA\;\approx\;\tfrac12\sum_{\text{cells}} h\,q^2\,\Delta A.
$$

Here \(dA\) is a small piece of the sea surface seen from above (on the grid, one cell's area \(\Delta A\)), so \(h\,dA\) is the volume of water in that piece and \(h\,q^2\,dA\) is “\(q^2\) carried by that much water”. The integral, or the sum on the grid, adds this up over the whole basin. The ½ is the same convention as in ½\(mv^2\). §5 measures exactly this sum from model output.

**Why stirring cannot change it.** Each column keeps its own \(q\) (see Potential vorticity, above), and each layer's volume is conserved: water only moves around. So stirring only moves the same set of \(q\) values to new places, carried by the same amounts of water, and any total built from them, \(Z\) included, stays fixed. Box 1 works this through in symbols.

??? note "Box 1 · Why stirring cannot change \(Z\), in symbols"

    Two facts:
    
    - \(Dq/Dt=0\). \(D/Dt\) is the rate of change seen while riding along with a water column, so this says each column carries its own \(q\) unchanged. It does not mean the water stops accelerating. A column can speed up, turn, or be squashed; its \(f+\zeta\) and its \(h\) can both change, but their ratio stays fixed. *Why nature obeys it:* Kelvin's circulation theorem says that, with no friction, the spin summed around a loop of water moving with the flow (counting Earth's spin, which is where \(f\) comes in) never changes. Shrink the loop round a thin column: its spin is about \((f+\zeta)\times\) area, and its volume, \(h\times\) area, is fixed because the layer's volume is conserved. Their ratio is \(q\), so \(q\) is carried unchanged.
    - \(\partial_t h+\nabla\cdot(h\mathbf{u})=0\). This is the continuity equation for one layer: thickness at a point changes only through the net inflow of water (\(h\mathbf{u}\) is the volume flux). Each layer's volume is conserved. (MOM6 here, as in ACCESS-OM3, is Boussinesq: density is treated as constant in this step, so volume stands in for mass.)
    
    **Step 1.** If \(q\) is fixed along a column, so is \(q^2\). Call it \(F\).
    
    $$
    F=q^2,\qquad \frac{DF}{Dt}=2q\,\frac{Dq}{Dt}=0.
    $$
    
    **Step 2.** Expand with the product rule:
    
    $$
    \begin{aligned}\partial_t(hF)+\nabla\cdot(h\mathbf{u}F)&=F\,\big[\partial_t h+\nabla\cdot(h\mathbf{u})\big]\\&\quad+h\,\big[\partial_t F+\mathbf{u}\cdot\nabla F\big].\end{aligned}
    $$
    
    **Step 3.** The first bracket is the continuity equation, so it is zero. The second is \(DF/Dt\), zero by step 1. That leaves
    
    $$
    \partial_t(hq^2)+\nabla\cdot(h\mathbf{u}q^2)=0,
    $$
    
    the same form as continuity, but for the amount of \(q^2\) the water carries. **Step 4.** Add this up over a closed basin: the divergence term becomes the flow of \(h\mathbf{u}q^2\) through the walls, which is zero, so \(dZ/dt=0\). Any other function of \(q\) in place of \(q^2\) works the same way.

*In the real ocean* this is a statement about stirring only: the large-scale flow neither makes nor destroys enstrophy, it just moves it into finer streaks, where viscosity and mixing finally remove it (as do wind and bottom friction). A grid scheme should behave the same way, and not invent enstrophy at the scale of a cell. This holds only with no wind and no friction. What stirring *does* change is where \(Z\) sits: in ever thinner streaks. [§5](#sec5) measures \(Z\) in model runs to see which schemes keep it.

On a grid, streaks cannot get thinner than one cell. A scheme that *conserves enstrophy* handles this cleanly. One that does not can invent extra streakiness at the grid scale, which shows up as speckle in vorticity maps.

Picture an eddy shed by the Gulf Stream or the Agulhas Current, about 100 km across. Lay a line of dye, or a chain of drifting floats, straight across its middle. Water near the centre goes round faster than water near the edge, so the line cannot stay straight: its inner part laps the outer part and it winds into a spiral whose arms get thinner every turn. Satellite images of ocean colour show exactly this, plankton-rich water drawn into spiral filaments around eddies. Now let the dye mark a band of thinner layer, and so higher \(q\).

The animation below shows this happening. A swirl winds a band of high \(q\) into thinner and thinner streaks; the enlarged cell shows the four corner values of \(q\), the ones every scheme averages, starting to disagree once a streak is narrower than a cell; and the chart shows what that does to the two [§3](#sec3) methods. The chart tracks energy (the net push), because that one can be computed from a drawing; for enstrophy the picture is the mirror image.

--8<-- "assets/coriolis-in-mom6/02_sec2_analytical-calculation.html"

| If the scheme fails to keep… | What you see in a run |
|---|---|
| energy | total kinetic energy creeps up or down with no forcing; in bad cases the run blows up |
| enstrophy | speckled, noisy vorticity at the grid scale; more viscosity needed to hide it |

## 3 · The two simplest schemes, and what ACCESS-OM3 uses { #sec3 }

MOM6 offers nine options in all. This section starts with the two simplest; the full menu comes just before the tiny-ocean runs.
{: .src }

Start with the problem from [§1](#sec1). To work out the Coriolis force on \(u\), the model needs the northward flow at the \(u\)-point, but no \(v\) is stored there. Nearby it has four northward transports, two above and two below, and a value of \(q\) at the corner above and the corner below.

There are two obvious ways to combine them, and they differ only in the order of two steps. It seems as if the order should not matter, and where \(q\) is the same at both corners it does not. But where \(q\) changes across a cell, the two orders give different answers, and each keeps a different one of the quantities in [§2](#sec2):

- **Multiply, then average.** Each corner's \(q\) multiplies its own pair, then the two results are averaged. This is `SADOURNY75_ENERGY`. It keeps energy exactly, but not enstrophy.
- **Average, then multiply.** Average the two \(q\)s, average all four transports, then multiply. This is `SADOURNY75_ENSTRO`. It keeps enstrophy exactly, but not energy.

<div class="sbs"><div><b>Multiply, then average</b> · <code>SADOURNY75_ENERGY</code><pre><code><span class="ku">CAu(I,j,k)</span> = 0.25 * &amp;
  ((<span class="kq">q(I,J)</span> * (<span class="kv">vh(i+1,J,k)</span> + <span class="kv">vh(i,J,k)</span>)) + &amp;
   (<span class="kq">q(I,J-1)</span> * (<span class="kv">vh(i,J-1,k)</span> + <span class="kv">vh(i+1,J-1,k)</span>))) * G%IdxCu(I,j)</code></pre><p class="src">ACCESS-NRI/MOM6 @ d11a149, MOM_CoriolisAdv.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L711-L713">lines 711–713</a>: multiply, then average</p></div><div><b>Average, then multiply</b> · <code>SADOURNY75_ENSTRO</code><pre><code><span class="ku">CAu(I,j,k)</span> = 0.125 * (G%IdxCu(I,j) * (<span class="kq">q(I,J)</span> + <span class="kq">q(I,J-1)</span>)) * &amp;
             ((<span class="kv">vh(i+1,J,k)</span> + <span class="kv">vh(i,J,k)</span>) + (<span class="kv">vh(i,J-1,k)</span> + <span class="kv">vh(i+1,J-1,k)</span>))</code></pre><p class="src">Same file, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L718-L719">lines 718–719</a>: average, then multiply</p></div></div>

The same two methods as MOM6 writes them. Left: each corner's `q` multiplies its own pair of transports, then the results are added (the ¼ makes it an average). Right: the two `q` are added and all four transports are added, then the sums are multiplied (⅛ = ½ × ¼).
{: .src }

--8<-- "assets/coriolis-in-mom6/03_sec3_worked-example-the-two-orders.html"

!!! note "The key point"

    When \(q\) is the same everywhere, the two schemes agree exactly. They differ only where \(q\) changes from corner to corner: where \(f\) changes with latitude, over sloping topography, where layers get thin, and in strong eddies. Those are the places to test.<br>**Why the order matters.** Call the corners 1 (above) and 2 (below), and \(V_1\), \(V_2\) the average of each corner's own pair of transports. Multiply-then-average gives \(\tfrac12(q_1V_1+q_2V_2)\). Average-then-multiply gives \(\tfrac12(q_1+q_2)\cdot\tfrac12(V_1+V_2)\). Their difference is \(\tfrac14(q_1-q_2)(V_1-V_2)\): zero unless \(q\) *and* the flow both change across the cell. It is the same as two shops with different prices and different sales: total takings equal average price times average sales only if the prices, or the sales, are the same. In the worked example above, \(\tfrac14(1.333-1.000)(75-100)=-2.08\), exactly the gap between the two schemes' answers (100.0 and 102.1).

### What ACCESS-OM3 uses today

| Config branch | CORIOLIS_SCHEME | BOUND_CORIOLIS |
|---|---|---|
| dev-MC_100km_jra_iaf <span class="sha">@ a4675be</span> | [SADOURNY75_ENSTRO](https://github.com/ACCESS-NRI/access-om3-configs/blob/a4675bebad2c7ef5883994f472e0cde392e9568d/MOM_input#L450) | [True](https://github.com/ACCESS-NRI/access-om3-configs/blob/a4675bebad2c7ef5883994f472e0cde392e9568d/MOM_input#L462) |
| dev-MC_25km_jra_iaf <span class="sha">@ b15101f</span> | [SADOURNY75_ENSTRO](https://github.com/ACCESS-NRI/access-om3-configs/blob/b15101f9d16b783e6dd090d76d34125acb931fd0/MOM_input#L482) | [True](https://github.com/ACCESS-NRI/access-om3-configs/blob/b15101f9d16b783e6dd090d76d34125acb931fd0/MOM_input#L494) |
| release-MC_25km_jra_iaf <span class="sha">@ 20e47a7</span> | [SADOURNY75_ENSTRO](https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/MOM_input#L474) | [True](https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/MOM_input#L486) |
| dev-MC_8km_jra_ryf <span class="sha">@ b1e78f0</span> | [SADOURNY75_ENSTRO](https://github.com/ACCESS-NRI/access-om3-configs/blob/b1e78f0571f0ea107970566630f4fd1cbc51280f/MOM_input#L450) | [True](https://github.com/ACCESS-NRI/access-om3-configs/blob/b1e78f0571f0ea107970566630f4fd1cbc51280f/MOM_input#L462) |
| dev-MC_panan4km_jra_ryf <span class="sha">@ 958840f</span> | [SADOURNY75_ENSTRO](https://github.com/ACCESS-NRI/access-om3-configs/blob/958840fd689c2558025576d61d758657f0c78e30/MOM_input#L421) | [True](https://github.com/ACCESS-NRI/access-om3-configs/blob/958840fd689c2558025576d61d758657f0c78e30/MOM_input#L433) |

Read from MOM_input at the commit shown for each branch of ACCESS-NRI/access-om3-configs (IAF configurations, 13 Nov 2026; the 8 km and 4 km configurations exist only as RYF). Each value links to its line. <a class="b ok" href="#chk-24" id="b-24">✔ 3 · pinned source</a>
{: .src }

So every resolution uses average-then-multiply. But that is not the whole story. In a real run the Coriolis force is shaped in three places, not one.

1. **The scheme** (`CORIOLIS_SCHEME`), as above.

2. **A safety clamp** (`BOUND_CORIOLIS = True`; set in [release-MC_25km_jra_iaf at 20e47a7, MOM_input](https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/MOM_input#L486)). After the scheme has produced its answer at a \(u\)-point, the model makes four rough estimates of the same force, each one a corner's \(f+\zeta\) times one neighbouring northward velocity \(v\) (`fv1` to `fv4` below). If the scheme's answer is bigger than the largest of the four, it is cut down to it; if smaller than the smallest, it is raised to it. That is the clamp: a ceiling and a floor set by the neighbours. Why: the schemes use \(q=(f+\zeta)/h\) times a transport \(vh\). Where the layer at a corner is much thinner than at the faces next to it, \(q\) is large and the product can overshoot every simple estimate. The rough estimates use \(v\) directly and never divide by \(h\), so they make a sensible bound. Most of the time the clamp does nothing; it acts where layers thin, over steep topography and in strong eddies. Where it does act, it replaces the scheme's balanced combination with a cut-off value, so neither conservation property holds exactly there.
    
    <pre><code>if (CS%bound&#95;Coriolis) then&#10;  ...&#10;  fv1 = <span class="kq">abs&#95;vort(I,J)</span> &#42; <span class="kv">v(i+1,J,k)</span>      ! four one-sided estimates of (f+zeta)v&#10;  ...&#10;  <span class="ku">CAu(I,j,k)</span> = min(<span class="ku">CAu(I,j,k)</span>, max&#95;fv)&#10;  <span class="ku">CAu(I,j,k)</span> = max(<span class="ku">CAu(I,j,k)</span>, min&#95;fv)</code></pre>
    
    MOM_CoriolisAdv.F90, [lines 884–895](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L884-L895)
    {: .src }

    **The clamp is not part of the scheme, and it is not MOM6's default.** Three facts from the source matter for everything that follows:

    * **It is off unless switched on.** `BOUND_CORIOLIS` defaults to `False`; ACCESS-OM3 switches it on at every resolution (table above). So what OM3 runs is not "the enstrophy scheme" but *enstrophy scheme + clamp*.
    * **It acts on whichever scheme is chosen.** The clamp runs after the scheme's answer is complete, for \(u\) and for \(v\) ([lines 1126–1139](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1126-L1139)), whatever `CORIOLIS_SCHEME` is: the energy scheme, the Arakawa schemes (after their extra terms, [lines 866–871](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L866-L871)) and the WENO schemes alike. The only exceptions are `ROBUST_ENSTRO`, which turns it off, and the energy scheme when `CORIOLIS_EN_DIS` is also on ([lines 2006–2018](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L2006-L2018)).
    * **It only has work to do because of how MOM6 moves layer thickness.** MOM6's own help text for the switch says it "would have no effect on the SADOURNY Coriolis scheme if it were possible to use centered difference thickness fluxes" ([same lines](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L2006-L2018)). MOM6 moves thickness with an upwind-biased (PPM) scheme instead, so the transports that enter the Coriolis term are not simple averages of the neighbouring thicknesses times velocity, and the scheme's answer can overshoot the simple estimates.

    What this means for the tests on this page: every comparison in an OM3-like set-up (the jet runs marked "as OM3", ANU-TUB, the Tasman Sea, the global 25 km run) changes `CORIOLIS_SCHEME` only and keeps the clamp on. They answer "what if OM3 used another scheme, clamp and all?", not "how does OM3 compare with MOM6 out of the box?" (energy scheme, no clamp). For the other schemes, the clamp may also cut off part of what makes them different. How often the clamp actually acts in a realistic ocean has not been measured here.

3. **The fast solver** ([`SPLIT = True`](https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/docs/MOM_parameter_doc.all#L4)). MOM6 steps the depth-averaged flow separately, with many small steps, because surface waves are fast. That solver computes its own Coriolis force for the depth-averaged flow, using multiply-then-average by default ([`SADOURNY = True`](https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/docs/MOM_parameter_doc.all#L1662)) and a simplified \(q\) ([`LINEARIZED_BT_CORIOLIS = True`](https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/docs/MOM_parameter_doc.all#L1706)). This solver only exists with split-explicit time stepping, MOM6's default, which ACCESS-OM3 keeps: its `MOM_input` does not set `SPLIT`, and the links here go to the parameter record of release-MC_25km_jra_iaf at 20e47a7.
    
    ```
    call get_param(param_file, mdl, "SADOURNY", CS%Sadourny, &
         "If true, the Coriolis terms are discretized with the "//&
         "Sadourny (1975) energy conserving scheme, otherwise "//&
         "the Arakawa & Hsu scheme is used. ...", default=.true.)
    ```
    
    MOM_barotropic.F90, [lines 5766–5771](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_barotropic.F90#L5766-L5771); the stencil itself is at [lines 3050–3063](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_barotropic.F90#L3050-L3063). Values confirmed in the 25 km MOM_parameter_doc.all. <a class="b ok" href="#chk-25" id="b-25">✔ 3 · pinned source</a>
    {: .src }

!!! note "Open question for the team"

    A comment in the MOM6 source, next to the `CORIOLIS_SCHEME` setting ([MOM_CoriolisAdv.F90](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L45-L46)), says the default energy scheme "is the safest choice then \[when\] the deformation radius is poorly resolved". The fast solver's own setting says the same ([`SADOURNY` in MOM_barotropic.F90](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_barotropic.F90#L5766-L5771)). That describes a 100 km grid, but also parts of finer ones: at high latitudes and on continental shelves the deformation radius is only a few km, so even an 8 km grid does not resolve it there, and boundary currents run along exactly those slopes. OM3 uses the other scheme at every resolution from 100 km to 4 km, which suggests the setting was inherited, not tuned <a class="b wn" href="#chk-26" id="b-26">✎ 6 · literature</a>. The experiments below are designed to show whether that matters. This page should not recommend a change without them.

### The full menu

| CORIOLIS_SCHEME | In one line | Aims to keep |
|---|---|---|
| `SADOURNY75_ENERGY` (default) | multiply, then average | energy; not enstrophy <a class="b ok" href="#chk-13" id="b-13">✔ 1 · Lean proof</a><a class="b ok" href="#chk-14" id="b-14">✔ 2a · run from source text</a> |
| `SADOURNY75_ENSTRO` | average, then multiply | enstrophy; energy only if q uniform <a class="b ok" href="#chk-15" id="b-15">✔ 1 · Lean proof</a><a class="b ok" href="#chk-16" id="b-16">✔ 2a · run from source text</a> |
| `ARAKAWA_HSU90` | a weighted mix of three corners | energy; enstrophy only for non-divergent flow <a class="b ok" href="#chk-17" id="b-17">✔ 2a · run from source text</a><a class="b ok" href="#chk-18" id="b-18">✔ 3 · pinned source</a> |
| `ARAKAWA_LAMB81` | a wider weighted mix | both <a class="b ok" href="#chk-19" id="b-19">✔ 2a · run from source text</a><a class="b ok" href="#chk-20" id="b-20">✔ 3 · pinned source</a> |
| `ARAKAWA_LAMB_BLEND` | a blend of the three above | depends on the blend <a class="b ok" href="#chk-21" id="b-21">✔ 3 · pinned source</a> |
| `ROBUST_ENSTRO` | "pseudo-enstrophy scheme": average \(f+\zeta\), divide by a thickness estimated from transport ÷ velocity | enstrophy, robust where layers vanish (source comment) <a class="b ok" href="#chk-22" id="b-22">✔ 3 · pinned source</a> |
| `WENOVI…_PV_ENSTRO` (3rd, 5th, 7th order) | like ENSTRO, but q is rebuilt from several corners, leaning upstream | neither exactly; smooths on purpose <a class="b wn" href="#chk-23" id="b-23">✎ 6 · literature</a> |

Names and descriptions from the source, [lines 33–46](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L33-L46). Related switches: `CORIOLIS_EN_DIS`, `BOUND_CORIOLIS`, `PV_ADV_SCHEME`.
{: .src }

**Two more of these in a little more detail**, because the Tasman runs in [§6](#sec6-tasman) also try them. Both fit the corner-and-transport picture above.

* `ARAKAWA_LAMB81` multiplies each of the four transports by a weighted mix of all four corner \(q\) values around the \(u\)-point (shares 2/24 and 1/24, [lines 576–583](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L576-L583)), instead of by one corner (ENERGY) or by the two-corner average (ENSTRO). It adds a small term made from *differences* between corner \(q\) values times the east–west transports ([lines 866–871](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L866-L871)). When \(q\) is the same at every corner, the shares add up so that it gives exactly ENSTRO's answer.
* `WENOVI5TH_PV_ENSTRO` keeps ENSTRO's product, one \(q\) times the mean of the four transports, but chooses that \(q\) differently. \(f+\zeta\) and the corner thickness are each rebuilt at the \(u\)-point from six corners on its north–south line, leaning towards the side the flow comes from and away from rough stretches, and then divided ([lines 805–837](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L805-L837)). In the tiny ocean below, that is why it gives about 0.90 instead of 1 at the thickness step: the rebuilt thickness sits close to the thicker, upstream side. The 3rd- and 7th-order versions use 4 and 8 corners.

Whether either difference matters in an eddying ocean is what those runs ask; until they are in, this is a description of the schemes, not a reason to prefer one.

All nine run in MOM6 on the tiny ocean below, and each one's formula is checked against the model there. Four of them are worked through in detail: the two Sadourny schemes, which are the two poles (one keeps energy, the other enstrophy), and the two Arakawa schemes, which also use the corners to the east and west; those four are also the ones drawn in the picture further down. `ARAKAWA_LAMB_BLEND` switches between those stencils depending on how much the thickness changes, `ROBUST_ENSTRO` adds a different idea, how thickness enters \(q\), and the three WENO options rebuild \(q\) from several corners.
{: .src }

### Running the schemes in MOM6: a tiny ocean, one step

To see the two ways of combining corners at work, here is the calculation with numbers the model produced itself. We ran the released ACCESS-OM3 build of MOM6 on Gadi for a single one-second step on a tiny ocean, once per scheme, and saved \(q\), the transports and the Coriolis acceleration at the moment the model used them.

#### The set-up { #toy-setup .sh }

**The tiny ocean.** 8 × 8 cells of 10 km, wrapping round in both directions, one layer, \(f = 10^{-4}\,\mathrm{s^{-1}}\) everywhere. Everything flows north at 0.1 m/s. The layer is 1200 m thick in the south-west, 800 m in the south-east, 600 m in the north-west and 400 m in the north-east. The sea floor follows the layer, so the sea surface is flat and no pressure force acts. So the thickness changes in both directions, by a different amount in each place: going east multiplies it by ⅔, going north halves it. The north–south change is what separates the two Sadourny schemes: the corners above and below the \(u\)-point get different \(q\), and the transports beside them differ. The east–west change matters only for the Arakawa schemes, which also use the corners to the east and west.

--8<-- "assets/coriolis-in-mom6/04_sec3_starting-state-read-from-the-m.html"

#### One *u*-point, two orders { #toy-orders .sh }

The [two-orders example](#toyanim) in the section on the two simplest schemes was exactly this calculation. Its six numbers are what the model saved at the worked *u*-point, inside the dashed box above: left from the run with `SADOURNY75_ENERGY`, right from the run with `SADOURNY75_ENSTRO`.

Both panels of the example are drawn from model output (left: the `toy-energy` run, right: `toy-enstro`); thickness from the input file. The \(u\)-point is on the east face of cell \(i = 4\). <a class="b ok" href="#chk-49" id="b-49">✔ 2b · compiled code</a>
{: .src }

#### Checking the hand calculation against the model { #toy-check .sh }

The numbers in the [two-orders example](#toyanim) are read from the model. The tables below check the other direction: that the formulas written on this page, applied by hand to those numbers, give the acceleration the compiled model computed. First, what each symbol in the code is, with its value here.

| Symbol in the code | What it is | Value here |
|---|---|---|
| `q(I,J)` | PV at the corner north of the u-point: (f + ζ) divided by the area-weighted mean thickness of the four cells around the corner, [lines 525–532](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L525-L532) | 1.333 |
| `q(I,J-1)` | PV at the corner south of it | 1.000 |
| `q(I±1,J), q(I±1,J-1)` | neighbouring corners, used only by the Arakawa schemes | 1.111, 1.667; 0.833, 1.250 |
| `vh(i,J), vh(i+1,J)` | northward volume transport v·h·dx through the north faces of the cells west and east of the u-point, [line 148](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L148) | 90, 60 |
| `vh(i,J-1), vh(i+1,J-1)` | the same through their south faces | 120, 80 |
| `G%IdxCu(I,j)` | 1 / grid spacing at the u-point, [line 99](https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_grid.F90#L99) | 1 / 10 km |
| `CAu − gKEu` | the Coriolis part of the u-acceleration (CAu also holds the kinetic-energy gradient, which is about 2e-12 m s⁻² here) | see table |

MOM6's own documentation covers both halves of this table: [Horizontal indexing and memory](https://mom6.readthedocs.io/en/main/api/generated/pages/Horizontal_Indexing.html) explains the index convention, and [Discrete Coriolis Term](https://mom6.readthedocs.io/en/main/api/generated/pages/Discrete_Coriolis.html) writes out the stencils for each scheme, in the same form as the hand formulas below. Index convention: lower-case `i`, `j` count cell centres; upper-case `I`, `J` count the faces and corners to the east and north of cell `i`, `j`. So `q(I,J)` sits at the north-east corner of cell \((i, j)\). Values of \(q\) are in \(10^{-7}\,\mathrm{m^{-1}\,s^{-1}}\); transports are `vh` divided by the grid spacing, in \(\mathrm{m^2\,s^{-1}}\), which is just \(v\) times the thickness at the face.
{: .src }

Multiply a \(q\) in those units by a transport and you get an acceleration in \(10^{-7}\,\mathrm{m\,s^{-2}}\). The right answer for a uniform ocean would be \(f v = 10^{-5}\,\mathrm{m\,s^{-2}}\), which is 100 in these units.

<div class="tw"><table class="toy"><tr><th>Scheme</th><th>By hand, in 10⁻⁷ m s⁻²</th><th>Hand, full precision (10⁻⁵ m s⁻²)</th><th>Model (10⁻⁵ m s⁻²)</th><th>Largest gap over all 64 u-points, as a fraction of the largest value</th></tr><tr><td><code>SADOURNY75_ENERGY</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">¼ × (1.333 × (90 + 60) + 1.000 × (120 + 80)) = <b>100.0</b></td><td class="n">0.999996315</td><td class="n">0.999996315</td><td class="n">2e-16</td></tr><tr><td><code>SADOURNY75_ENSTRO</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">⅛ × (1.333 + 1.000) × (90 + 60 + 120 + 80) = <b>102.1</b></td><td class="n">1.020828335</td><td class="n">1.020828335</td><td class="n">2e-16</td></tr><tr><td><code>ARAKAWA_HSU90</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">a·60 + b·90 + c·120 + d·80, with a = 0.3333, b = 0.2870, c = 0.2639, d = 0.2986 (each one twelfth of three corner q values) = <b>101.4</b></td><td class="n">1.013884390</td><td class="n">1.013884390</td><td class="n">3e-16</td></tr><tr><td><code>ARAKAWA_LAMB81</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">four corners per transport with shares 2/24 and 1/24, plus a term from the neighbouring east-west transports, here only 4.2e-05 = <b>102.1</b></td><td class="n">1.020828679</td><td class="n">1.020828679</td><td class="n">2e-16</td></tr><tr><td><code>ARAKAWA_LAMB_BLEND</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">blends Arakawa–Lamb, Arakawa–Hsu and Sadourny energy, with weights set by how much the thickness changes around each cell (<a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L585-L618">lines 585–618</a>). Here no cell's thickness ratio exceeds 3:1, so the weights pick pure Arakawa–Lamb everywhere and the result equals it exactly</td><td class="n">1.020828679</td><td class="n">1.020828679</td><td class="n">2e-16</td></tr><tr><td><code>ROBUST_ENSTRO</code><br><a class="b ok" href="#chk-50" id="b-50">✔ 2b · compiled code</a></td><td class="ar">mean of the two corner \(f+\zeta\) times the summed transports, divided by the sum of four effective thicknesses (each one a transport divided by its velocity, kept between the two neighbouring thicknesses), <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L751">lines 729–751</a>. The model uses the thickness and velocity from the middle of the step, which the run does not save; estimated as the mean of the start and the end of the step, the hand value agrees to 9e-10 at all 64 u-points. = <b>100.0</b></td><td class="n">0.999994539</td><td class="n">0.999994539</td><td class="n">9e-10<br><span class="nn">estimated mid-step inputs</span></td></tr><tr><td><code>WENOVI3RD_PV_ENSTRO</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">\(f+\zeta\) and the corner thickness are each rebuilt at the u-point from the 4 corners on its north–south line, leaning towards the side the flow comes from (here south), with weights that avoid rough stretches; the rebuilt thickness is kept between its two neighbours (1000 and 750 m). Here it is 965.4 m, so q = 1.036, times the same mean transport as ENSTRO, 87.5, = <b>90.6</b></td><td class="n">0.906359014</td><td class="n">0.906359014</td><td class="n">4e-16</td></tr><tr><td><code>WENOVI5TH_PV_ENSTRO</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">\(f+\zeta\) and the corner thickness are each rebuilt at the u-point from the 6 corners on its north–south line, leaning towards the side the flow comes from (here south), with weights that avoid rough stretches; the rebuilt thickness is kept between its two neighbours (1000 and 750 m). Here it is 970.6 m, so q = 1.030, times the same mean transport as ENSTRO, 87.5, = <b>90.1</b></td><td class="n">0.901494126</td><td class="n">0.901494126</td><td class="n">4e-16</td></tr><tr><td><code>WENOVI7TH_PV_ENSTRO</code><br><a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a></td><td class="ar">\(f+\zeta\) and the corner thickness are each rebuilt at the u-point from the 8 corners on its north–south line, leaning towards the side the flow comes from (here south), with weights that avoid rough stretches; the rebuilt thickness is kept between its two neighbours (1000 and 750 m). Here it is 949.4 m, so q = 1.053, times the same mean transport as ENSTRO, 87.5, = <b>92.2</b></td><td class="n">0.921619208</td><td class="n">0.921619208</td><td class="n">4e-16</td></tr></table></div>

#### Every scheme at every point { #toy-all .sh }

The worked point is one of 64 *u*-points. The next figure shows every scheme's answer at all of them.

--8<-- "assets/coriolis-in-mom6/05_sec3_model-output-every-toy-run.html"

What the panels show, scheme by scheme (values in units of \(f v\), so 1 is exact):

<ul class="tp-res"><li><b>ENERGY</b> (<code>SADOURNY75_ENERGY</code>): <b>1.0000</b> everywhere. Exact: each corner's q meets only its own transports.</li><li><b>ENSTRO</b> (<code>SADOURNY75_ENSTRO</code>): <b>1.0208</b> at the worked point; 1.0000 to 1.0417 over all 64 points. Off only in whole rows, beside a north–south thickness step (j = 4|5, and 8|1 where the ocean wraps round). There the corners above and below have different q, so the gap ¼ (q₁ − q₂)(V₁ − V₂) from the <a href="#toyanim">two-orders figure</a> is not zero.</li><li><b>AH90</b> (<code>ARAKAWA_HSU90</code>): <b>1.0139</b> at the worked point; 0.9667 to 1.0611 over all 64 points. Off in rows and columns too: it also uses the corners to the east and west.</li><li><b>AL81</b> (<code>ARAKAWA_LAMB81</code>): <b>1.0208</b> at the worked point; 0.9500 to 1.0931 over all 64 points. The same pattern as Arakawa–Hsu, larger; its extra east–west term is zero here because u = 0.</li><li><b>AL_BLEND</b> (<code>ARAKAWA_LAMB_BLEND</code>): <b>1.0208</b> at the worked point; 0.9500 to 1.0931 over all 64 points. Identical to Arakawa–Lamb: no cell's thickness ratio exceeds 3:1, so the blend picks it fully.</li><li><b>ROBUST</b> (<code>ROBUST_ENSTRO</code>): <b>1.0000</b> everywhere. Exact in this set-up.</li><li><b>WENO 3rd</b> (<code>WENOVI3RD_PV_ENSTRO</code>): <b>0.9064</b> at the worked point; 0.9064 to 1.1691 over all 64 points. Off in the rows beside the thickness steps, by more than any fixed-scheme scheme; it takes q from the upstream (here southern) side, weighted by how smooth q is.</li><li><b>WENO 5th</b> (<code>WENOVI5TH_PV_ENSTRO</code>): <b>0.9015</b> at the worked point; 0.9014 to 1.1638 over all 64 points. Similar to 3rd order, with a wider stencil.</li><li><b>WENO 7th</b> (<code>WENOVI7TH_PV_ENSTRO</code>): <b>0.9216</b> at the worked point; 0.9216 to 1.2500 over all 64 points. The largest single departure (+25 %), at the wrap-round step.</li></ul>

A single step across sharp thickness jumps is a hard test for the WENO schemes, which are built to reconstruct smooth fields, so their numbers here say little about a real ocean.

<div class="three" markdown>
<div markdown>
**The maths predicts**multiply-then-average gives 100, which is \(f v\). That is special to this set-up: each corner's thickness is the average of the thicknesses at its two transports, so each corner's \(q\) times its own pair of transports gives twice \(f\,v\): here 1.333 × (90 + 60) = 200 and 1.000 × (120 + 80) = 200, and ¼ × (200 + 200) = 100. Average-then-multiply gives about 102, because it also applies the higher \(q\) of the thinner northern corner to the larger southern transports. Arakawa–Hsu lands between the two.
</div>
<div markdown>
**The model does**the same, to every digit printed. The table compares the model's number with the hand formula at all 64 \(u\)-points, not just this one. <a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a>
</div>
<div markdown>
**The gap tells you**the largest difference at any of the 64 points, divided by the largest value of the term, is about \(10^{-16}\), the size of rounding in double precision. So the formulas described in [§3](#sec3) are what the compiled model computes, for all nine schemes (`ROBUST_ENSTRO` to 10⁻⁹, because its mid-step inputs have to be estimated; see its row), on a uniform grid without land. The small departures from round numbers (0.999996 rather than 1) are real: the state moves a little during the one-second step, and the hand calculation uses that moved state too.
</div>
</div>

!!! note "Still to do with this toy"

    The same state with the safety clamp on (`BOUND_CORIOLIS`), with the fast solver on (`SPLIT`, `SADOURNY`), with a sheared flow so that relative vorticity enters \(q\). Each run is a branch made by the ACCESS Experiment Generator from one YAML file (`toy-energy`, `toy-enstro`, `toy-ah90`, `toy-al81`, `toy-alblend`, `toy-robust`, `toy-weno3`, `toy-weno5`, `toy-weno7`), run with Payu.

### What is proved about them

**From products to physics.** The Fortran computes products of \(q\) with transports. The physical question is whether, added up over the whole ocean, those products ever push the flow: the work done by the Coriolis term is transport × acceleration, summed. In the real ocean it is zero at every point, \(u(fv)+v(-fu)=0\). On the grid, \(u\) and \(v\) live in different places, so the cancellation can only happen in pairs. The diagram shows how: with multiply-then-average, each corner value of \(q\) sends exactly the same product into the two neighbouring \(u\)-equations and, with the opposite sign, into the two neighbouring \(v\)-equations, so its contribution to the work cancels corner by corner, for any flow.

--8<-- "assets/coriolis-in-mom6/06_sec3_figt.html"

Shares of ¼ as in the code; \(uA, uB\) are the transports at the \(u\)-points above and below the corner, \(vL, vR\) those at the \(v\)-points to its left and right.
{: .src }

That is what the first Lean theorem below states, and what the proof assistant checks for every possible flow on the grid, not just for the cases we happened to try: a statement about the numerical scheme's physics. The other theorems give the rest of the picture: average-then-multiply does no work when \(q\) is uniform but can when it is not, and for enstrophy the roles swap. The proofs cover the scheme in space only; the clamp, the fast solver and time stepping can each break exact conservation in a real run, which is what the experiments in [§4](#sec4) and [§5](#sec5) measure. Lean also checks the page's own claims; [Appendix C](#lean-guide) says more about that, and how to read the proofs.

**Time stepping is a separate question.** Even for one water column with uniform \(f\), where the force itself does no work, the time step can still change the energy. One forward-Euler step, \(u' = u + \tau v,\ v' = v - \tau u\) with \(\tau = f\Delta t\), gives \(u'^2 + v'^2 = (1+\tau^2)(u^2+v^2)\): the speed grows every step (the second claim in the Lean file). Cushman-Roisin and Beckers (*Introduction to Geophysical Fluid Dynamics*, §2.6) show the same growth and conclude that the scheme is unstable however small the time step. MOM6 does not step Coriolis this way; the point is only that a proof about the spatial scheme says nothing about the time stepping, so a change in a run's energy has to be traced before it is blamed on either.

In plain words: the first scheme (multiply, then average: `SADOURNY75_ENERGY`) never does net work, whatever the flow. The second (average, then multiply: `SADOURNY75_ENSTRO`) does no net work when \(q\) is uniform, and can do net work when it is not. For enstrophy the roles swap: the second scheme keeps it exactly, the first does not.

<pre><code><span class="kk">theorem</span> <span class="kn">sadourny&#95;energy&#95;conserves</span> (<span class="kq">q</span> <span class="kv">uh</span> <span class="kv">vh</span> : Idx → Idx → α) :&#10;    keTendency <span class="kv">uh</span> <span class="kv">vh</span> (CAu4&#95;energy <span class="kq">q</span> <span class="kv">vh</span>) (CAv4&#95;energy <span class="kq">q</span> <span class="kv">uh</span>) = 0 := <span class="kk">by</span>&#10;  <span class="kk">simp</span> &#91;keTendency, gridSum, sum3, CAu4&#95;energy, CAv4&#95;energy&#93;&#10;  <span class="kk">grind</span>&#10;&#10;<span class="kk">theorem</span> <span class="kn">sadourny&#95;enstro&#95;conserves&#95;if&#95;q&#95;uniform</span> (q₀ : α) (<span class="kv">uh</span> <span class="kv">vh</span> : Idx → Idx → α) :&#10;    keTendency <span class="kv">uh</span> <span class="kv">vh</span> (CAu8&#95;enstro (<span class="kk">fun</span> &#95; &#95; =&#62; q₀) <span class="kv">vh</span>) (CAv8&#95;enstro (<span class="kk">fun</span> &#95; &#95; =&#62; q₀) <span class="kv">uh</span>) = 0 := <span class="kk">by</span>&#10;  <span class="kk">simp</span> &#91;keTendency, gridSum, sum3, CAu8&#95;enstro, CAv8&#95;enstro&#93;&#10;  <span class="kk">grind</span>&#10;<span class="kk">end</span> CGrid&#10;&#10;<span class="kk">theorem</span> <span class="kn">sadourny&#95;enstro&#95;does&#95;not&#95;conserve&#95;energy</span> :&#10;    ∃ <span class="kq">q</span> <span class="kv">uh</span> <span class="kv">vh</span> : Idx → Idx → Int,&#10;      keTendency <span class="kv">uh</span> <span class="kv">vh</span> (CAu8&#95;enstro <span class="kq">q</span> <span class="kv">vh</span>) (CAv8&#95;enstro <span class="kq">q</span> <span class="kv">uh</span>) ≠ 0 :=&#10;  ⟨<span class="kk">fun</span> I J =&#62; <span class="kk">if</span> I = 0 ∧ J = 0 <span class="kk">then</span> 1 <span class="kk">else</span> 0,&#10;   <span class="kk">fun</span> I j =&#62; <span class="kk">if</span> I = 0 ∧ j = 0 <span class="kk">then</span> 1 <span class="kk">else</span> 0,&#10;   <span class="kk">fun</span> i J =&#62; <span class="kk">if</span> i = 0 ∧ J = 2 <span class="kk">then</span> 1 <span class="kk">else</span> 0, <span class="kk">by</span> <span class="kk">decide</span>⟩&#10;&#10;<span class="kk">theorem</span> <span class="kn">sadourny&#95;enstro&#95;conserves&#95;enstrophy</span> (<span class="kq">q</span> <span class="kv">uh</span> <span class="kv">vh</span> : Idx → Idx → α) :&#10;    enstrophyTendency&#95;enstro <span class="kq">q</span> <span class="kv">uh</span> <span class="kv">vh</span> = 0 := <span class="kk">by</span>&#10;  <span class="kk">simp</span> &#91;enstrophyTendency&#95;enstro, gridSum, sum3, curl, sum4dh, dh, CAu8&#95;enstro, CAv8&#95;enstro&#93;&#10;  <span class="kk">grind</span>&#10;<span class="kk">end</span> Enstrophy&#10;&#10;<span class="kk">theorem</span> <span class="kn">sadourny&#95;energy&#95;does&#95;not&#95;conserve&#95;enstrophy</span> :&#10;    ∃ <span class="kq">q</span> <span class="kv">uh</span> <span class="kv">vh</span> : Idx → Idx → Int, enstrophyTendency&#95;energy <span class="kq">q</span> <span class="kv">uh</span> <span class="kv">vh</span> ≠ 0 :=&#10;  ⟨<span class="kk">fun</span> I J =&#62; <span class="kk">if</span> I = 0 ∧ J = 0 <span class="kk">then</span> 1 <span class="kk">else</span> 0,&#10;   <span class="kk">fun</span> I j =&#62; <span class="kk">if</span> I = 0 ∧ j = 0 <span class="kk">then</span> 1 <span class="kk">else</span> 0,&#10;   <span class="kk">fun</span> i J =&#62; <span class="kk">if</span> i = 0 ∧ J = 1 <span class="kk">then</span> 1 <span class="kk">else</span> 0, <span class="kk">by</span> <span class="kk">decide</span>⟩</code></pre>

New to Lean? [Appendix C](#lean-guide) reads these lines one at a time.
{: .src }

| Same test with random numbers, 64×64 grid | net push ÷ total push |
|---|---|
| multiply-then-average | 9e-19 (zero to round-off) |
| average-then-multiply, uniform q | 3e-18 (zero to round-off) |
| average-then-multiply, varying q | 3e-03 (not zero) |
| Enstrophy change, same grid | net change ÷ total |
| average-then-multiply | 4e-18 (zero to round-off) |
| multiply-then-average | 3e-02 (not zero) |

<a class="b ok" href="#chk-7" id="b-7">✔ 1 · Lean proof</a><a class="b ok" href="#chk-8" id="b-8">✔ 2a · run from source text</a> Lean 4.35 on a 3×3 periodic grid. The hand copy of the two stencils used in the proofs matches the source text exactly on random fields. So the two schemes are mirror images: each keeps one quantity exactly and not the other. Still to do: the same theorems for the Arakawa schemes.

### Four schemes in one picture

**How to read the panels.** Every scheme does the same job. It builds `CAu(I,j)`, the Coriolis push on the red \(u\)-point, as a sum of products: a corner value of \(q\), times one of the four northward transports beside the \(u\)-point (blue arrows), times a share. The schemes differ only in the shares: which corners' \(q\) each transport is paired with, and with how much weight. Each panel shows the shares for one transport, and the other three are mirror images, so one panel describes a whole scheme. A gold dot marks a corner whose \(q\) multiplies that transport; the gold fraction is its share. Drawn faintly behind each panel is the [§1](#sec1) picture: the two cells, and the dashed boxes that group each corner with its own two transports. The energy scheme stays inside those boxes; the others reach across them. For example, the energy panel has one dot of ¼ at the corner beside the arrow, so that transport contributes ¼ × \(q\)(that corner) × transport. The enstrophy panel has two dots of ⅛, giving ⅛ × (\(q\) above + \(q\) below) × transport: the “average \(q\) first” of [§3](#sec3).

The diagram is not drawn by hand. A script reads the assignment statements out of the pinned Fortran file, runs them, and measures each share by switching on one corner and one transport at a time. The same script then tests what each scheme conserves:

Take just one of the four transports the \(u\)-point uses, the blue arrow to the upper right of the \(u\)-point. Ask one question: *which corners' \(q\) does it get multiplied by, and how much of each?*

<div class="fkey">
<span><i class="sw cvk"></i>the one transport this panel follows, <code>vh(i+1,J)</code>: the 60 in the toy</span>
<span><i class="sw cgk"></i>the other three transports (mirror images)</span>
<span><i class="sw qdk"></i>a corner whose q multiplies it; the gold fraction is its share</span>
<span><i class="sw qek"></i>a corner it ignores</span>
<span>small grey numbers: the toy's q at each corner (10⁻⁷ m⁻¹ s⁻¹)</span></div>

--8<-- "assets/coriolis-in-mom6/07_sec3_panels.html"

Each panel follows one transport. Do the same for all four and add them up, and you get each scheme's number in the toy table above. Each cell is effective \(q\) × transport = contribution, in the same units as before (10⁻⁷ m s⁻²).

<div class="tw"><table class="toy"><tr><th>Scheme</th><th><code>vh(i,J)</code></th><th><code>vh(i+1,J)</code></th><th><code>vh(i,J-1)</code></th><th><code>vh(i+1,J-1)</code></th><th>Arakawa–Lamb <code>uh</code> term</th><th>Total</th></tr><tr><td><code>SADOURNY75_ENERGY</code></td><td class="n">0.333 × 90 = 30.0</td><td class="n">0.333 × 60 = 20.0</td><td class="n">0.250 × 120 = 30.0</td><td class="n">0.250 × 80 = 20.0</td><td class="n">–</td><td class="n"><b>100.0</b></td></tr><tr><td><code>SADOURNY75_ENSTRO</code></td><td class="n">0.292 × 90 = 26.3</td><td class="n">0.292 × 60 = 17.5</td><td class="n">0.292 × 120 = 35.0</td><td class="n">0.292 × 80 = 23.3</td><td class="n">–</td><td class="n"><b>102.1</b></td></tr><tr><td><code>ARAKAWA_HSU90</code></td><td class="n">0.287 × 90 = 25.8</td><td class="n">0.333 × 60 = 20.0</td><td class="n">0.264 × 120 = 31.7</td><td class="n">0.299 × 80 = 23.9</td><td class="n">–</td><td class="n"><b>101.4</b></td></tr><tr><td><code>ARAKAWA_LAMB81</code></td><td class="n">0.266 × 90 = 24.0</td><td class="n">0.330 × 60 = 19.8</td><td class="n">0.269 × 120 = 32.2</td><td class="n">0.326 × 80 = 26.1</td><td class="n">+4.2e-05</td><td class="n"><b>102.1</b></td></tr></table></div>

Shares from `schemes.json` (measured from the source text, check 2a); \(q\) and transports from each scheme's own toy run. The build stops unless every total equals the hand result in the toy table to rounding. <a class="b ok" href="#chk-48" id="b-48">✔ 2b · compiled code</a>
{: .src }

Shares measured from the source text; bigger dot, bigger share. The small grey numbers and the line under each panel use the toy's values from above. <a class="b ok" href="#chk-9" id="b-9">✔ 2a · run from source text</a><a class="b ok" href="#chk-10" id="b-10">✔ 3 · pinned source</a>
{: .src }

- **Energy:** each transport is multiplied only by the \(q\) at the corner it sits beside (the dashed boxes in [§1](#sec1)), never by the far corner's \(q\).
- **Enstrophy:** every transport gets the same blend of the two corners beside the \(u\)-point.
- **Arakawa–Hsu:** each transport blends its three nearest corners equally.
- **Arakawa–Lamb:** each transport blends four corners unequally, plus a small correction that uses the two neighbouring \(u\)-transports (shares of ±1/24, not drawn).

In every panel the shares add up to ¼. So all four schemes are the same average when \(q\) is uniform. They only differ in how they spread the weight when it is not.

| Run from the source text, 12×12 grid, random fields | energy change | enstrophy change | enstrophy change, non-divergent flow |
|---|---|---|---|
| `SADOURNY75_ENERGY` | zero | 1e-01 | 1e-01 |
| `SADOURNY75_ENSTRO` | 5e-02 | zero | zero |
| `ARAKAWA_HSU90` | zero | 5e-03 | zero |
| `ARAKAWA_LAMB81` | zero | zero | zero |

"zero" means below 1e-12 of the gross change, i.e. round-off. <a class="b ok" href="#chk-11" id="b-11">✔ 2a · run from source text</a>
{: .src }

This matches what the source file says about each scheme: Arakawa–Hsu keeps energy, and enstrophy only when the flow is non-divergent; Arakawa–Lamb keeps both.

--8<-- "assets/coriolis-in-mom6/08_sec3_mock-up-synthetic-numbers-layo.html"

<a class="b ph" href="#chk-12" id="b-12">◻ 4 · model run</a>

## 4 · Warm-up experiments, where the right answer is known { #sec4 }

**From here on, the page tests the ideas rather than explaining them.** The test is always the same: run one set-up once per scheme, and compare. Start with problems whose answer is known exactly, so that any gap between model and answer must come from the numerics. Then move to harder ones. In smooth flow the schemes should agree; where \(q\) changes sharply from cell to cell ([§3](#sec3)), they should part company.

Each problem on this rung has a pen-and-paper solution, which acts as the answer key. In all of them the fast solver from [§3](#sec3) is switched off (`SPLIT = False`), so the chosen scheme is the only part of the model computing the Coriolis force.

### Rung 1 · A wind-driven gyre

Wind blows over a closed basin. Without rotation the water just circulates evenly. With rotation that is the same at every latitude, still even. Only when \(f\) increases northward does the flow pile up against the western wall: a Gulf Stream.

<div class="three" markdown>
<div markdown>
**The maths predicts**a western boundary current of width \(\delta_M=(A_h/\beta)^{1/3}\), set by viscosity \(A_h\) and the northward change of \(f\), \(\beta\). <a class="b wn" href="#chk-27" id="b-27">✎ 6 · literature</a>
</div>
<div markdown>
**The model does**runs of a closed one-layer basin under a steady wind (MOM6's built-in `1gyre` wind): no rotation, uniform rotation, rotation varying with latitude, then the last one again with each scheme. <a class="b ok" href="#chk-28" id="b-28">✔ 4 · model run</a>
</div>
<div markdown>
**The gap tells you**flow here is smooth and viscous, so the schemes should agree with each other and with the formula. If they do not, something other than the scheme is wrong. This rung checks the set-up, and shows why Coriolis matters at all. <a class="b ph" href="#chk-29" id="b-29">◻ 5 · exact solution</a>
</div>
</div>

--8<-- "assets/coriolis-in-mom6/09_sec4_model-output-mom6-release-buil.html"

**How close is the match?** In these runs the current first reverses 3.77 Munk widths from the wall, against 3.63 in Munk's solution. Read that with care. The viscosity was picked after test runs: with one 8 times smaller, the current reversed at 5.06 widths. Later runs showed why. This set-up has no bottom-drag law, but its vertical viscosity (1 m² s⁻¹, the MOM6 test-case value) acts as a bottom drag and adds a second, Stommel-like boundary layer. With that viscosity cut to 10⁻⁶ m² s⁻¹, the reversal moves to 3.25 widths. So the close match partly reflects the choice of set-up, and the exact reversal also depends on the slow interior flow, which Munk's formula leaves out. What this rung does show cleanly is that the six schemes agree with each other, as they should in smooth flow.

The next figure checks the same run a different way, by asking which forces balance across the current.

--8<-- "assets/coriolis-in-mom6/10_sec4_model-output-mom6-release-buil.html"

### Rung 2 · A vortex that should sit still

A round eddy in which the inward pressure force, the Coriolis force and the outward fling of the curved flow all balance. Nothing is left over to change it.

<div class="three" markdown>
<div markdown>
**The maths predicts**nothing happens, forever: \(f\,v_\theta+v_\theta^2/r=g\,\partial\eta/\partial r\).
</div>
<div markdown>
**The model does**start MOM6 from exactly that eddy and watch for 50 rotation periods, once per scheme. <a class="b ph" href="#chk-30" id="b-30">◻ 4 · model run</a>
</div>
<div markdown>
**The gap tells you**any drift, wobble or radiated waves were created by the scheme. This is the cleanest single number for ranking them. <a class="b ph" href="#chk-31" id="b-31">◻ 5 · exact solution</a>
</div>
</div>

--8<-- "assets/coriolis-in-mom6/11_sec4_mock-up-synthetic-numbers-layo.html"

### Rung 3 · A slow planetary wave

Because \(f\) changes with latitude, a displaced column of water is pulled back and overshoots, by the skater rule. The result is a wave that always travels westward. A sloping sea floor does the same job as changing \(f\).

<div class="three" markdown>
<div markdown>
**The maths predicts**a definite westward speed: \(\omega=-\beta k/(k^2+l^2+L_d^{-2})\). <a class="b wn" href="#chk-32" id="b-32">✎ 6 · literature</a>
</div>
<div markdown>
**The model does**launch one wave in a channel and time it, for three schemes, once with changing \(f\) and once with a sloping floor. <a class="b ph" href="#chk-33" id="b-33">◻ 4 · model run</a>
</div>
<div markdown>
**The gap tells you**here \(q\) varies across the domain, so the schemes start to differ. The error in wave speed shows by how much. <a class="b ph" href="#chk-34" id="b-34">◻ 5 · exact solution</a>
</div>
</div>

--8<-- "assets/coriolis-in-mom6/12_sec4_mock-up-synthetic-numbers-layo.html"

## 5 · The main experiment: a jet that breaks into eddies { #sec5 }

An eastward jet in a channel that wraps around, given a small kick, with no friction. The jet is unstable: it meanders, then rolls up into eddies. This is the simplest flow that is both turbulent and still has exact rules.

<div class="three" markdown>
<div markdown>
**The maths predicts**first, the meanders grow at a rate set by the jet shape. After that, total energy and total enstrophy stay exactly constant, because nothing is forcing or rubbing the flow.
</div>
<div markdown>
**The model does**the same jet run with each scheme, tracking energy, enstrophy and how speckled the vorticity is. <a class="b ok" href="#chk-35" id="b-35">✔ 4 · model run</a>
</div>
<div markdown>
**The gap tells you**energy drifting means the scheme pushes when it should only steer. Enstrophy growing or speckle appearing means it invents streakiness. This is the direct measure of each scheme's usefulness.
</div>
</div>

### Three versions, one for each known difficulty

| Version | What makes it hard | What we expect, to be tested |
|---|---|---|
| A · Fine grid | lots of eddies and thin streaks | enstrophy-keeping schemes give the cleanest vorticity |
| B · Coarse grid | eddies smaller than the grid can properly hold, as in a 100 km model | the energy scheme is safest (per the source comment) |
| C · Layer thinning to nothing at a ridge | dividing by a thickness near zero | Arakawa–Hsu was designed for this <a class="b wn" href="#chk-36" id="b-36">✎ 6 · literature</a> |

--8<-- "assets/coriolis-in-mom6/13_sec5_model-output-mom6-release-buil.html"

--8<-- "assets/coriolis-in-mom6/14_sec5_model-output-mom6-release-buil.html"

| Scheme | A · fine | B · coarse | C · thin layer |
|---|---|---|---|
| SADOURNY75_ENERGY | -4.72 % / -73.4 % / 0.01 | -24.56 % / -52.1 % / 0.15 | – |
| SADOURNY75_ENSTRO | -5.47 % / -74.5 % / 0.03 | -21.07 % / -54.6 % / 0.15 | – |
| ARAKAWA_HSU90 | -5.28 % / -74.5 % / 0.03 | -30.88 % / -68.5 % / 0.18 | – |
| ARAKAWA_LAMB81 | -5.29 % / -74.5 % / 0.03 | -31.56 % / -71.3 % / 0.23 | – |
| ARAKAWA_LAMB_BLEND | -5.29 % / -74.5 % / 0.03 | -31.56 % / -71.3 % / 0.23 | – |
| ROBUST_ENSTRO | -12.28 % / -65.1 % / 0.11 | -24.71 % / -61.3 % / 0.20 | – |
| What OM3 uses (ENSTRO + clamp + fast solver) | – | – | – |

**What to notice.** On the fine grid (A) the schemes hardly differ. Every run loses about 5 % of its energy to the weak viscosity and about three-quarters of its enstrophy, and the vorticity stays smooth. `ROBUST_ENSTRO` is the exception, losing more than twice as much energy. On the coarse grid (B), where the eddies are only a few cells across, the schemes separate: the runs lose between 21 % (`SADOURNY75_ENSTRO`) and 32 % (`ARAKAWA_LAMB81`) of their energy, and the Arakawa schemes and `ROBUST_ENSTRO` leave more grid-scale speckle than the two Sadourny schemes. So the choice matters most where [§3](#sec3) said it would: where \(q\) changes a lot from one cell to the next. These are single runs of an unstable flow, so differences of a few per cent between schemes may be chance; [§6](#sec6) shows how to measure chance with nudged copies.

Each cell, at the end of the run: change in energy / change in enstrophy (both as defined under the figure above) / speckle score, the share of the upper-layer vorticity variance left after subtracting its 3 × 3 local average (0 = smooth, larger = grid-scale noise). Version C is not run yet. All 28 gyre and jet runs come from two base configurations (branches `gyre` and `jet` of [mom6-coriolis-configs](https://github.com/chrisb13/mom6-coriolis-configs)) and two sweep files (`experiment-generator/gyre_schemes.yaml`, `experiment-generator/jet.yaml`) through the ACCESS Experiment Generator, run with Payu. 27 are bit-for-bit identical to a first set of hand-built runs; the 28th (version B, `ROBUST_ENSTRO`) differs by one rounding unit from day 1 because it ran on 4 processors instead of 1. The other schemes give identical answers on 1 and 4 processors, so `ROBUST_ENSTRO` appears not to be reproducible across processor layouts: worth checking with the MOM6 developers. <a class="b ok" href="#chk-37" id="b-37">✔ 4 · model run</a>
{: .src }

### Does the fast solver change the answer?

Repeat version A with the fast solver on. If changing the scheme now makes little difference, but flipping the fast solver's own switch does, then for depth-averaged flow the setting people usually discuss is not the one in charge.

--8<-- "assets/coriolis-in-mom6/15_sec5_model-output-mom6-release-buil.html"

<a class="b ok" href="#chk-38" id="b-38">✔ 4 · model run</a>

## 6 · Scaling up: oceans with eddies { #sec6 }

The tiny ocean showed that the two methods give different numbers at a single point. The question that matters for ACCESS-OM3 is whether that difference adds up to anything in a realistic ocean.

Two things make this harder to test than it sounds. Most of the ocean's kinetic energy is in eddies, so the model has to be fine enough to form them. And the model has to be run long enough to settle (spun up) before the copies split off; otherwise a difference between schemes could just be the two copies drifting towards the same state at different speeds. The tests below branch off from a spun-up run (for ANU-TUB a short one; see its cautions) and use the same yardstick for chance in each.

### An idealised basin: ANU-TUB at 0.25° { #sec6-tub }

A 0.25° global run costs too much for a quick test, so this one uses ANU-TUB: an idealised ocean in a 40°-wide basin running from 70°S to 70°N, with an Antarctic-like shelf in the south, a channel like Drake Passage, steady winds and surface temperature set by latitude. Its grid is 0.25°, the same as the 25 km ACCESS-OM3.

Eddies bring a complication: they are chaotic. A change too small to matter grows until the eddies are in different places. So before asking whether the scheme matters, we need a yardstick for chance.

The test: spin up ANU-TUB for five years with ENSTRO. Then run three copies for three more years: one unchanged, one switched to ENERGY, and one unchanged except that its temperature is nudged by a millionth of a degree. The nudged copy changes nothing physical. Whatever difference it shows from the unchanged run is chance, and a scheme effect has to be bigger than that to count.

??? note "How the nudged copies are made, and how to check one"

    **What changes.** The nudged copy starts from a copy of the same restart file (the saved state of the ocean at the moment the copies split off). One field in it is changed: ocean temperature. Every ocean grid cell gets its own small random change, drawn from a bell curve with mean zero and standard deviation one millionth of a degree (10⁻⁶ °C). The largest change anywhere is about 5 millionths of a degree. Nothing else in the restart changes: not salinity, currents, sea level or land, and not the files of the sea-ice, atmosphere or river components.

    **Why it works.** A millionth of a degree is far below anything an instrument could measure, or anything that changes the ocean's physics. But eddies are chaotic, so the change grows until the eddies sit in different places. The nudged copy is the same model with the same scheme, given different luck, which is the yardstick we want.

    **Repeatable.** The random numbers come from a fixed seed, so the same seed gives the same nudged restart, bit for bit. ANU-TUB used seed 17112026; the two Tasman copies used seeds 1 and 2.

    **One practical catch (ACCESS-OM3 only).** ACCESS-OM3 restart files carry a checksum for each field, and the model refuses to start if a field no longer matches it. After adding the nudge, the script recomputes temperature's checksum. It also leaves land cells at exactly zero, because the model's own checksum skips some all-land areas. (The first attempt at the Tasman copies missed this and stopped at start-up; the error is kept with the runs.)

    **The scripts.** [`perturb_restart.py`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/scripts/perturb_restart.py) makes a nudged copy:

    ```bash
    python perturb_restart.py <restart dir> <new restart dir> <seed> [--ocean-only]
    ```

    and [`check_perturbation.py`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/scripts/check_perturbation.py) compares it with the original, file by file and field by field, and reports what differs and by how much. Run on the restarts actually used:

    | Nudged restart | Fields that differ | Ocean cells changed | Land cells changed | Spread of the change |
    |---|---|---|---|---|
    | ANU-TUB 0.25°, seed 17112026 | `Temp` only | 9 600 000 of 9 600 000 | none | 1.00 × 10⁻⁶ °C |
    | Tasman 1/4°, seeds 1 and 2 | `Temp` only | 1 000 350 of 1 000 350 | none | 1.00 × 10⁻⁶ °C |
    | Tasman 1/10°, seeds 1 and 2 | `Temp` only | 6 272 775 of 6 272 775 | none | 1.00 × 10⁻⁶ °C |
    | Tasman 1/20°, seeds 1 and 2 | `Temp` only | 25 100 025 of 25 100 025 (one cell unchanged in seed 2: its random change was smaller than the last stored digit) | none | 1.00 × 10⁻⁶ °C |

    The Tasman steps are listed in order in [`README-tasman.md`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/README-tasman.md).

For the ocean as a whole, it is not. Total kinetic energy with ENERGY differs from ENSTRO by -1.8 to +0.9 % across the three years, and the nudged copy differs by -0.6 to +1.1 %. The two are the same size.

By depth, one band stands out (figure). Between 200 m and 1 km, ENERGY has less kinetic energy than ENSTRO in all three years (-1.7, -1.7, -3.9 %), while the nudged copy stays within 1.2 %. Below 3 km, ENERGY was about 5 % higher in the first two years, but by the third year the difference had gone.

--8<-- "assets/coriolis-in-mom6/17_sec6_model-output-anu-tub-0-25-gadi.html"

So over the whole basin the scheme makes no difference larger than chance; what remains is a small loss, a few per cent, at intermediate depths. ANU-TUB has simpler coastlines and sea floor than the real ocean, and no sea ice or rivers. Over steep, realistic sea floor the schemes may differ more (see [§3](#sec3): they differ where \(q\) changes sharply from corner to corner), so the next tests use realistic ACCESS-OM3 configurations.

!!! note "Cautions"

    ANU-TUB is a simplified basin, not ACCESS-OM3; the global 25 km ACCESS-OM3 runs [below](#sec6-25km) test the real configuration. There is only one nudged copy, so the yardstick is rough; two or three more would show whether the 200 m–1 km gap is real. The spin-up was short: kinetic energy was still rising when the branches started, so the deep ocean is far from settled. And these runs say nothing about which scheme is closer to the real ocean.

### A realistic sea at three grid spacings: the Tasman Sea { #sec6-tasman }

ANU-TUB left one question open: does the difference stay small in an ocean with real coastlines and a real sea floor? The Tasman Sea, between Australia and New Zealand, is a good place to look. The East Australian Current runs down its western side, separates from the coast and sheds eddies, and the sea floor has steep slopes and ridges. It is also small enough to run at three grid spacings: 1/4°, 1/10° and 1/20° (about 25, 10 and 5 km).

The model is ACCESS-OM3 cut down to the region (145–180°E, 48–25°S), with the same physics settings as the global 25 km (for 1/4°) and 8 km (for 1/10° and 1/20°) configurations. At its open edges the model is fed currents, temperature and salinity from a higher-resolution global model (ACCESS-OM2-01), and the weather is the same repeating year every year. Each grid spacing was first spun up for 10 years with ENSTRO. Then, from that state, four copies were run from 1910 (for the years in the table): ENSTRO continued unchanged, ENERGY (only `CORIOLIS_SCHEME` changed: OM3's clamp, `BOUND_CORIOLIS`, stays on, see [§3](#sec3)), and two nudged copies of ENSTRO (the yardstick for chance, made as described in the box above).

The answer depends on the grid spacing (figure). Each year's whole-sea kinetic energy is compared with ENSTRO's in the same year; the table gives the range over the years:

| Grid | Years | ENERGY, change from ENSTRO | Nudged copies, change from ENSTRO | Years with ENERGY below both copies | Time for the nudge to grow to half its full size |
|---|---|---|---|---|---|
| 1/4° | 1910–1919 | -8.3 to -3.4 % | -4.2 to +3.9 % | 10 of 10 | about 2.4 years |
| 1/10° | 1910–1919 | -4.1 to +2.9 % | -5.3 to +6.4 % | 8 of 10 | about 8 months |
| 1/20° | 1910–1913 | -1.8 to +2.3 % | -3.1 to +5.9 % | 2 of 4 | about 4 months |

At 1/4°, ENERGY has less kinetic energy than ENSTRO in every year, and less than both nudged copies in 10 of 10: a real effect of the scheme. At 1/10° ENERGY is lower than ENSTRO in 7 of 10 years and the lowest of the four runs in 6 (chance alone would make it the lowest about one year in four), but by no more than the copies themselves spread from year to year: at most a small tendency in the same direction as at 1/4°. At 1/20° it is inside the range of chance.

--8<-- "assets/coriolis-in-mom6/18_sec6_model-output-tasman-ke-by-res.html"

How fast the nudge grows matters for reading this (second figure). At 1/4° the nudged copies stay close to ENSTRO for about 2.4 years, so in the first years they understate chance. The 1/4° runs were therefore continued to 1919: well after the copies have drifted apart, ENERGY is still below both of them in 10 of 10 years. At 1/20° the nudge reaches half its full size within about 4 months, so the copies are a fair yardstick for nearly all of its 4 years (1910–1913). The 1/20° runs, the most expensive, were not continued beyond 1913.

--8<-- "assets/coriolis-in-mom6/19_sec6_model-output-tasman-divergence.html"

**Two more schemes at 1/4°.** `ARAKAWA_LAMB81` and `WENOVI5TH_PV_ENSTRO` (both described in [§3](#sec3)) were also run at 1/4°, from the same restart and over the same years, again changing only `CORIOLIS_SCHEME`. Both lose more kinetic energy than ENERGY. Whole-sea kinetic energy changes from ENSTRO's by -17.0 to -12.5 % with LAMB81 and -19.5 to -15.7 % with WENO5 (ENERGY: -8.3 to -3.4 %), below both nudged copies in every year. Surface eddy kinetic energy is lower too (-11.7 to -2.3 % and -14.8 to -8.6 %), while ENERGY's is, if anything, higher (+2.2 to +9.8 %, against -5.7 to +7.9 % for the nudged copies). The gap does not build up slowly. After 30 days it is already -14 % (LAMB81) and -19 % (WENO5), and ENERGY's is -8 %; after that it stays about the same size. So the flow adjusts to each scheme within weeks, as if each scheme simply removes a share of the energy, rather than the circulation slowly drifting into a different state. For WENO5 this is no surprise: it leans upstream, which smooths on purpose. For LAMB81, which is not built to smooth, there is no simple explanation yet. These are single runs in one small region at one grid spacing. They show that the choice of scheme can matter at 1/4°, not which scheme is right.

So with realistic coastlines and sea floor the scheme does matter at 1/4°, unlike in ANU-TUB at the same grid spacing, and the effect fades as the grid gets finer and the eddies are better resolved.

!!! note "Cautions"

    The region is small and its edges are fixed by another model, which holds the large-scale flow in place; a global run could respond differently. In the global 25 km test below, the same box loses about as much kinetic energy as here, while the ocean as a whole loses much less. Two nudged copies give only a rough yardstick. The runs are short (1/4° 10 years, 1/10° 10 years, 1/20° 4 years); the deep ocean has barely begun to respond. Kinetic energy is one number; the global run suggests the loss here is below the surface, but its depth structure is still to be looked at. And none of this says which scheme is closer to the real ocean.

### The whole ocean at 25 km: global ACCESS-OM3 { #sec6-25km }

The Tasman Sea is held in place at its edges by another model. The last test removes that: the global ACCESS-OM3 configuration at 25 km (1/4°), with sea ice, the same physics as the Tasman runs at 1/4°, and the same repeating year of weather. It had already been run for 20 years with ENSTRO. From 1 January 1920 three copies were run alongside it: ENERGY (only `CORIOLIS_SCHEME` changed, clamp kept on) and two nudged copies of ENSTRO. The original run itself serves as ENSTRO; a one-month rerun from the same restart matched it bit for bit, so any difference comes from the one change.

These runs save less than the Tasman runs (no daily sea level or surface currents), so the figure uses what they do save: whole-depth kinetic energy, surface kinetic energy from the daily surface speed, and the variance of sea level, a measure of the eddies.

The result is the same in kind as in the Tasman Sea at 1/4°, but smaller. Whole-ocean kinetic energy with ENERGY differs from ENSTRO's by -1.4 to -1.1 %, below both nudged copies in every year; the copies stay within -0.6 to +0.4 %. Surface kinetic energy is lower too (-1.0 to -0.3 %, below both copies in every year; copies -0.5 to +0.4 %). Sea-level variance shows no consistent difference: -0.7 to +1.5 % against the copies' -1.2 to +0.0 %, below both copies in 2 years, above both in 1 year and between them in the rest. As at 1/4° in the Tasman Sea, the gap is there from the first year and does not grow.

--8<-- "assets/coriolis-in-mom6/20_sec6_model-output-om3-25km-global.html"

The nudged copies take about 1.7 years to drift half as far apart as ENERGY and ENSTRO (right panel), so in the first years they understate chance. The kinetic-energy gap is just as clear in the later years, when they have drifted apart. The mean sea level shows the same thing: averaged over 1923–1924, ENERGY's differs from ENSTRO's by 2.0 cm (root mean square over the ocean), about twice the 1.1 cm that separates the copies.

Where in the ocean is the difference? Splitting the whole-depth kinetic energy by region (`om3_25km_regional.py`) answers this. In a box around the Tasman Sea (145–180°E, 48–25°S) whole-depth kinetic energy with ENERGY differs from ENSTRO's by -8.9 to -4.3 %, below both copies in every year (copies -1.9 to +0.8 %). That is close to the -8.3 to -3.4 % of the regional Tasman runs at 1/4°, so the regional model was not misled by its edges: the Tasman Sea simply responds more than the ocean as a whole. Near the surface the Tasman eddies are, if anything, slightly stronger with ENERGY (surface eddy kinetic energy above both copies in 4 of 5 years), as in the regional runs, so the loss there is below the surface. Most of the global deficit, 74 %, is in the Southern Ocean (40–65°S, -6.2 to -3.8 %). It is not in the eddy-rich currents: in the 10 % of the ocean with the most surface eddy energy the change is only -0.9 to -0.2 %, and 90 % of the deficit is in the remaining 90 %. In the Gulf Stream, Kuroshio and Agulhas boxes it goes up in some years and down in others, with no consistent sign. (These regional numbers are computed from monthly output and give a slightly larger global change, -2.0 to -1.5 %, than the model's own total above, so read them as where the change is rather than its exact size.)

So in the global model at 25 km the choice of scheme changes the ocean's kinetic energy by about one per cent: a real but small effect. The Tasman Sea is one of the places where it is largest, in the global run as in the regional ones.

!!! note "Cautions"

    The runs are short (5 years): the deep ocean has hardly begun to respond, and a slow drift could still appear. Two nudged copies give only a rough yardstick. ENERGY was compared only with ENSTRO here; the other schemes were run only in the Tasman Sea. And none of this says which scheme is closer to the real ocean.

## 7 · Run list for Gadi { #sec7 }

Every model run on this page is a branch made by the [ACCESS Experiment Generator](https://github.com/ACCESS-NRI/access-experiment-generator) from one sweep file in [mom6-coriolis-configs](https://github.com/chrisb13/mom6-coriolis-configs), and run with payu. Within a sweep, each branch differs from the first by one setting (the scheme, or for a nudged copy the restart). Each sweep file's header says what to set before running it and gives the exact `qsub` lines; [reproduce.md](reproduce.md) says which script reads which runs.

### Run

| Set | Section | Sweep file | Branches | Runs |
|---|---|---|---|---|
| Tiny ocean | [§3](#sec3) | [`toy_all.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/toy_all.yaml) | all nine `CORIOLIS_SCHEME` options, one 1 s step | 9 |
| Gyre (L1) | [§4](#sec4) | [`gyre_schemes.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/gyre_schemes.yaml) | six schemes on a varying-\(f\) gyre; no rotation; uniform \(f\) | 8 |
| Gyre, boundary-current checks | [§4](#sec4) | [`gyre_munk.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/gyre_munk.yaml), [`gyre_nodrag.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/gyre_nodrag.yaml) | run length, wind, grid, viscosity; no bottom drag | 4 + 2 |
| Jet A, B (J-A, J-B) | [§5](#sec5) | [`jet.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/jet.yaml) | six schemes × version A (10 km) and B (40 km) | 12 |
| Jet, fast solver (J-split, J-OM3) | [§5](#sec5) | [`jet.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/jet.yaml) | six schemes with `SPLIT = True`; ENSTRO with `SADOURNY` flipped; ENSTRO + clamp + split, as OM3 | 8 |
| ANU-TUB 0.25° | [§6](#sec6) | [`anu_tub_spinup.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/anu_tub_spinup.yaml), then [`anu_tub_branches.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/anu_tub_branches.yaml) | 5-year spin-up; then ENSTRO, ENERGY, one nudged ENSTRO, 3 years each | 1 + 3 |
| Tasman Sea 1/4° | [§6](#sec6-tasman) | [`tasman_ryf_4th.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/tasman_ryf_4th.yaml) | ENSTRO, ENERGY, two nudged ENSTRO, `ARAKAWA_LAMB81`, `WENOVI5TH_PV_ENSTRO`; 1910–1919 | 6 |
| Tasman Sea 1/10°, 1/20° | [§6](#sec6-tasman) | [`tasman_ryf_10th.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/tasman_ryf_10th.yaml), [`tasman_ryf_20th.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/tasman_ryf_20th.yaml) | ENSTRO, ENERGY, two nudged ENSTRO (1/10° 1910–1919; 1/20° 1910–1913) | 4 + 4 |
| Global ACCESS-OM3 25 km | [§6](#sec6-25km) | [`om3_25km_ryf.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/om3_25km_ryf.yaml) | ENERGY, two nudged ENSTRO, 1920–1924; ENSTRO is the original run itself, after a one-month bit-for-bit check | 3 + 1 |

The Tasman runs start from a 10-year ENSTRO spin-up at each grid spacing ([README-tasman.md](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/README-tasman.md)); every eddying set uses OM3's settings, clamp included ([§3](#what-access-om3-uses-today)).

### Planned, not run

| Set | Base case | What varies | Runs |
|---|---|---|---|
| L2 vortex | new, one layer, wraps both ways | 6 schemes, `SPLIT = False` | 6 |
| L3 wave | new, one layer, channel | \{ENERGY, ENSTRO, AL81\} × \{varying f, sloping floor\} | 6 |
| J-C | jet, version C (layer thinning at a ridge) | 6 schemes, `SPLIT = False` | 6 |
| J-bound | jet, version A | \{ENERGY, ENSTRO\} with `BOUND_CORIOLIS = True`, `SPLIT = False` | 2 |
| P2 | `Phillips_2layer` | 6 schemes, `SPLIT = True` | 6 |

The small cases were designed to write `PV`, `RV`, `CAu`, `CAv`, `rvxu`, `rvxv`, `gKEu`, `gKEv`, `KE_Coradv`, `uh`, `vh`, `h`, and the energy in `ocean.stats`; enstrophy is computed afterwards from `PV` and `h`.

Diagnostic names confirmed in the MOM6 source <a class="b ok" href="#chk-39" id="b-39">✔ 3 · pinned source</a>. The vortex, wave and jet version C cases are new and still need starting states and settings designed and tested <a class="b ph" href="#chk-40" id="b-40">◻ 4 · model run</a>.
{: .src }

## 8 · Guiding principles: every claim gets its own check { #sec8 }

These six rules govern the whole project and belong in the handover document. The number on every badge above points to a row here.

| # | Kind of claim | How it is checked | Today |
|---|---|---|---|
| <a class="b ok" href="#chk-41" id="b-41">✔ 1 · Lean proof</a> | "This formula has this property" | Lean proves it | both Sadourny schemes, for energy and enstrophy (9 theorems); Arakawa schemes to do |
| <a class="b ok" href="#chk-42" id="b-42">✔ 2a · run from source text</a> | "That formula is what the MOM6 source says" | a script reads the statements from the pinned Fortran file and runs them; no retyping. The script, what it extracted and its output are in [Appendix B](#appB); [Appendix A](#appA) says what “run” means | done for four schemes; hand copies match exactly |
| <a class="b ok" href="#chk-43" id="b-43">✔ 2b · compiled code</a> | "…and it is what the compiled model computes" | run the released executable on a tiny ocean and reproduce its output by hand | done for the worked example in [§3](#sec3): four schemes match to rounding at all 64 u-points. Random-field tests still to do |
| <a class="b ok" href="#chk-44" id="b-44">✔ 3 · pinned source</a> | "MOM6 has not changed since" | quoted code is pinned to a commit and line; an alarm fires if those lines change | 9 code ranges re-pinned at d11a149, the commit of the released executable; checksums unchanged from 729f612; a one-character change is caught |
| <a class="b ph" href="#chk-45" id="b-45">◻ 4 · model run</a> | "The full model behaves this way" | energy-budget output from real runs | needs the Gadi runs in [§7](#sec7) |
| <a class="b ph" href="#chk-46" id="b-46">◻ 5 · exact solution</a> | "The physics is right" | compare with the pen-and-paper solution | rungs 1–3 to run |
| <a class="b wn" href="#chk-47" id="b-47">✎ 6 · literature</a> | "The literature says so" | read and cite the paper or textbook | deferred by agreement |

No sentence goes on the final page without one of these behind it, and each badge is generated from the check's result, never typed by hand.

## Appendix A · What “run” means on this page { #appA }

Wherever this page says something was run, checked or measured, it means the following, and no more.

- **Model runs (check 2b), 12 Nov 2026.** Claude Code (an AI assistant) working in Chris Bull's account on NCI Gadi, project tm70. The nine toy runs are branches of a local Payu configuration repository, generated by the ACCESS Experiment Generator (in the `payu/1.3.6_1` module) from one YAML file, `toy_all.yaml`, starting from commit `e176eb7`. Each branch changes only `CORIOLIS_SCHEME`. Payu ran each branch as a batch job on the `normalsr` queue (Sapphire Rapids nodes; the executable does not run on older Gadi CPUs). Executable: `mom6-solo` from the released module `access-om3/2026.05.004` (component access-mom6/2026.05.003, MOM6 commit d11a149), md5 `4785d157c76c30d8d01baf7d0f69d218` as recorded in Payu's manifest. All nine cases were also run with a stand-alone script (runs/run_mom6.pbs); the Payu runs are bit-for-bit identical to those ([Appendix B](#appB)).
- **Source-text checks (2a) and the change alarm (3).** Re-run on Gadi on 12 Nov with Python 3.12.13 and NumPy 2.4.6 against a MOM6 checkout at d11a149. The numbers match those first produced on 11 Nov in a temporary cloud machine.
- **Lean proofs (1).** Run on 11 Nov in that temporary cloud machine with Lean 4.35.0 (core only, no Mathlib). Not yet re-run on Gadi.
- **What it does not mean.** Nobody else has reproduced any of it yet. The configuration repository is local to Gadi and not yet shared, and the page's scripts are not yet in a repository. Treat the results as claims to be re-checked until they are.

## Appendix B · The scripts and their output { #appB }

The scripts and data below sit in this page's folder; the model configurations are in [mom6-coriolis-configs](https://github.com/chrisb13/mom6-coriolis-configs). [Reproducing the page](reproduce/) gives the steps, from the model runs to the figures.

### Check 1 · Lean

[`lean/Coriolis.lean`](lean/Coriolis.lean): the 9 theorems and their proofs.

??? note "Output of: lean Coriolis.lean"

    ```
    Not re-run on Gadi: Lean is not installed there yet. The 11 Nov sandbox run accepted all 9 theorems (exit code 0).
    ```

No errors and exit code 0 mean every theorem was accepted. The “depends on axioms” lines list Lean's standard axioms; the absence of `sorryAx` means no proof was skipped.
{: .src }

### Check 2a · Run from the source text

[`scripts/fsrc.py`](scripts/fsrc.py): reads the Fortran statements and runs them.

??? note "The statements it extracted, after mechanical rewriting (python3 fsrc.py MOM6)"

    ```
    == SADOURNY75_ENERGY
        cau[i,j] = 0.25 * ((q[i,j] * (vh[i+1,j] + vh[i,j])) + (q[i,j-1] * (vh[i,j-1] + vh[i+1,j-1]))) * 1.0
        cav[i,j] = - 0.25* ((q[i-1,j]*(uh[i-1,j] + uh[i-1,j+1])) + (q[i,j]*(uh[i,j] + uh[i,j+1]))) * 1.0
    == SADOURNY75_ENSTRO
        cau[i,j] = 0.125 * (1.0 * (q[i,j] + q[i,j-1])) * ((vh[i+1,j] + vh[i,j]) + (vh[i,j-1] + vh[i+1,j-1]))
        cav[i,j] = -0.125 * (1.0 * (q[i-1,j] + q[i,j])) * ((uh[i-1,j] + uh[i-1,j+1]) + (uh[i,j] + uh[i,j+1]))
    == ARAKAWA_HSU90
        a[i,j] = (q[i,j] + (q[i+1,j] + q[i,j-1])) * c1_12
        d[i,j] = ((q[i,j] + q[i+1,j-1]) + q[i,j-1]) * c1_12
        b[i,j] = (q[i,j] + (q[i-1,j] + q[i,j-1])) * c1_12
        c[i,j] = ((q[i,j] + q[i-1,j-1]) + q[i,j-1]) * c1_12
        cau[i,j] = (((a[i,j] * vh[i+1,j]) + (c[i,j] * vh[i,j-1])) + ((b[i,j] * vh[i,j]) + (d[i,j] * vh[i+1,j-1]))) * 1.0
        cav[i,j] = - (((a[i-1,j] * uh[i-1,j]) + (c[i,j+1] * uh[i,j+1])) + ((b[i,j] * uh[i,j]) + (d[i-1,j+1] * uh[i-1,j+1]))) * 1.0
    == ARAKAWA_LAMB81
        a[i-1,j] = (2.0*(q[i,j] + q[i-1,j-1]) + (q[i-1,j] + q[i,j-1])) * c1_24
        d[i-1,j] = ((q[i,j] + q[i-1,j-1]) + 2.0*(q[i-1,j] + q[i,j-1])) * c1_24
        b[i,j] = ((q[i,j] + q[i-1,j-1]) + 2.0*(q[i-1,j] + q[i,j-1])) * c1_24
        c[i,j] = (2.0*(q[i,j] + q[i-1,j-1]) + (q[i-1,j] + q[i,j-1])) * c1_24
        ep_u[i,j] = ((q[i,j] - q[i-1,j-1]) + (q[i-1,j] - q[i,j-1])) * c1_24
        ep_v[i,j] = (-(q[i,j] - q[i-1,j-1]) + (q[i-1,j] - q[i,j-1])) * c1_24
        cau[i,j] = (((a[i,j] * vh[i+1,j]) + (c[i,j] * vh[i,j-1])) + ((b[i,j] * vh[i,j]) + (d[i,j] * vh[i+1,j-1]))) * 1.0
        cau[i,j] = cau[i,j] + ((ep_u[i,j]*uh[i-1,j]) - (ep_u[i+1,j]*uh[i+1,j])) * 1.0
        cav[i,j] = - (((a[i-1,j] * uh[i-1,j]) + (c[i,j+1] * uh[i,j+1])) + ((b[i,j] * uh[i,j]) + (d[i-1,j+1] * uh[i-1,j+1]))) * 1.0
        cav[i,j] = cav[i,j] + ((ep_v[i,j]*vh[i,j-1]) - (ep_v[i,j+1]*vh[i,j+1])) * 1.0
    ```

[`scripts/schemes_check.py`](scripts/schemes_check.py): conservation tests and stencil shares.

??? note "Output of: python schemes_check.py (first lines; relative changes)"

    ```
    SADOURNY75_ENERGY {'energy': '-1.9e-17', 'enstrophy': '-1.5e-01', 'enstrophy_nondivergent': '-1.1e-01', 'uniform_q_matches_ENERGY': '0.0e+00', 'hand_copy_vs_source': '0.0e+00'}
    SADOURNY75_ENSTRO {'energy': '5.4e-02', 'enstrophy': '0.0e+00', 'enstrophy_nondivergent': '2.9e-17', 'uniform_q_matches_ENERGY': '2.2e-16', 'hand_copy_vs_source': '0.0e+00'}
    ARAKAWA_HSU90 {'energy': '-3.5e-17', 'enstrophy': '-5.1e-03', 'enstrophy_nondivergent': '0.0e+00', 'uniform_q_matches_ENERGY': '2.2e-16'}
    ARAKAWA_LAMB81 {'energy': '0.0e+00', 'enstrophy': '6.1e-18', 'enstrophy_nondivergent': '-2.2e-17', 'uniform_q_matches_ENERGY': '2.2e-16'}
    ...
    ```

[`data/schemes.json`](data/schemes.json): the measured shares the figure is drawn from.

[`scripts/figures.py`](scripts/figures.py): draws the C-grid and four-scheme figures as theme-aware SVG; the four-scheme panels come from schemes.json.

[`scripts/swm.py`](scripts/swm.py): the hand-typed Python copy that is compared with the source.

### Check 2b · The worked example, run through the compiled model

[`toy_all.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/toy_all.yaml): the Experiment Generator sweep (nine branches).

[`config.yaml`](https://github.com/chrisb13/mom6-coriolis-configs/blob/toy-8x8/config.yaml): the Payu configuration of the base case.

[`MOM_input`](https://github.com/chrisb13/mom6-coriolis-configs/blob/toy-8x8/MOM_input): the base case (tc0 with the toy settings); branches change only CORIOLIS_SCHEME.

[`diag_table`](https://github.com/chrisb13/mom6-coriolis-configs/blob/toy-8x8/diag_table): instantaneous, double-precision output after one step.

[`input/make_inputs.py`](https://github.com/chrisb13/mom6-coriolis-configs/blob/toy-8x8/input/make_inputs.py): makes the toy's input files (it replaces the earlier make_config_repo.py).

[`gen_and_run.pbs`](https://github.com/chrisb13/mom6-coriolis-configs/blob/main/experiment-generator/pbs/gen_and_run.pbs): the batch job that runs the generator and then Payu on each branch.

??? note "Payu manifest of the executable (toy-energy run)"

    ```
    format: yamanifest
    version: 1.0
    ---
    work/mom6-solo:
      fullpath: /g/data/vk83/apps/spack/1.1/release/linux-x86_64_v4/access-mom6-2026.05.003-ld7hklzo5ajizx5u4yl74i4ijberrpv6/bin/mom6-solo
      hashes:
        binhash: 2c98d152c38b0d15db14fddd891b0e04
        md5: 4785d157c76c30d8d01baf7d0f69d218
    ```

??? note "compare_eg.py: Payu runs against the first stand-alone runs, bit for bit"

    ```python
    """Compare the Experiment Generator + payu toy runs with the stopgap runs, bit for bit.
    Usage: python -I compare_eg.py <launch dir>"""
    import glob, sys, pathlib, difflib
    import numpy as np, netCDF4
    L = pathlib.Path(sys.argv[1])
    M = {"toy-energy": "SADOURNY75_ENERGY", "toy-enstro": "SADOURNY75_ENSTRO", "toy-ah90": "ARAKAWA_HSU90",
         "toy-al81": "ARAKAWA_LAMB81", "toy-alblend": "ARAKAWA_LAMB_BLEND", "toy-robust": "ROBUST_ENSTRO"}
    ok = True
    for b, s in M.items():
        new = pathlib.Path(glob.glob(str(L / f"lab/archive/coriolis_toy-{b}-*/output000"))[0]); old = L / f"runs/toy/{s}"
        a, c = netCDF4.Dataset(new / "toy.nc"), netCDF4.Dataset(old / "toy.nc")
        vs = [v for v in c.variables if v in a.variables]
        bad = [v for v in vs if not np.array_equal(np.asarray(a[v][:]), np.asarray(c[v][:]))]
        pd = [l for l in difflib.unified_diff((old / "MOM_parameter_doc.all").read_text().splitlines(),
                                              (new / "MOM_parameter_doc.all").read_text().splitlines(), n=0, lineterm="")
              if l[:1] in "+-" and l[:3] not in ("+++", "---")]
        ok &= not bad and not pd
        print(f"{b:12s} ({new.parent.name}): {len(vs)} variables, {len(bad)} differ; MOM_parameter_doc.all lines differing: {len(pd)}")
    print("ALL IDENTICAL" if ok else "DIFFERENCES FOUND"); sys.exit(0 if ok else 1)
    ```

??? note "Output of: python compare_eg.py"

    ```
    toy-energy   (coriolis_toy-toy-energy-4d919e9f): 19 variables, 0 differ; MOM_parameter_doc.all lines differing: 0
    toy-enstro   (coriolis_toy-toy-enstro-7ac827b6): 19 variables, 0 differ; MOM_parameter_doc.all lines differing: 0
    toy-ah90     (coriolis_toy-toy-ah90-5c345e4b): 19 variables, 0 differ; MOM_parameter_doc.all lines differing: 0
    toy-al81     (coriolis_toy-toy-al81-89ab3adc): 19 variables, 0 differ; MOM_parameter_doc.all lines differing: 0
    toy-alblend  (coriolis_toy-toy-alblend-71edc292): 19 variables, 0 differ; MOM_parameter_doc.all lines differing: 0
    toy-robust   (coriolis_toy-toy-robust-6cd59190): 19 variables, 0 differ; MOM_parameter_doc.all lines differing: 0
    ALL IDENTICAL
    exit code 0
    ```

[`scripts/check_toy.py`](scripts/check_toy.py): the hand formulas and the comparison.

??? note "Output of: python check_toy.py"

    ```
    SADOURNY75_ENERGY    model 0.999996314552  hand 0.999996314552  max err/max|model| 1.7e-16  PASS
    SADOURNY75_ENSTRO    model 1.020828335092  hand 1.020828335092  max err/max|model| 1.6e-16  PASS
    ARAKAWA_HSU90        model 1.013884389937  hand 1.013884389937  max err/max|model| 3.2e-16  PASS
    ARAKAWA_LAMB81       model 1.020828679191  hand 1.020828679191  max err/max|model| 1.5e-16  PASS
    ARAKAWA_LAMB_BLEND   model 1.020828679191  hand 1.020828679191  max err/max|model| 1.5e-16  PASS
    ROBUST_ENSTRO        model 0.999994539310  hand 0.999994538513  max err/max|model| 9.3e-10  PASS  (h, v: mean of start and end of step)
    WENOVI3RD_PV_ENSTRO  model 0.906359013545  hand 0.906359013545  max err/max|model| 4.3e-16  PASS
    WENOVI5TH_PV_ENSTRO  model 0.901494125855  hand 0.901494125855  max err/max|model| 4.4e-16  PASS
    WENOVI7TH_PV_ENSTRO  model 0.921619208425  hand 0.921619208425  max err/max|model| 4.1e-16  PASS
    exit code 0
    ```

[`scripts/toy_section.py`](scripts/toy_section.py): builds the worked-example section and figure from the output.

### Check 3 · Change alarm

[`scripts/check_pins.py`](scripts/check_pins.py): the change alarm; it fails if any quoted MOM6 line range no longer matches its recorded checksum.

[`data/pins.json`](data/pins.json): the pinned line ranges and their checksums.

??? note "Output of: python3 check_pins.py MOM6"

    ```
    ok      src/core/MOM_CoriolisAdv.F90:33-46  list of CORIOLIS_SCHEME options
    ok      src/core/MOM_CoriolisAdv.F90:525-532  definition of q (abs_vort / h_q)
    ok      src/core/MOM_CoriolisAdv.F90:576-583  ARAKAWA_LAMB81 weights a,b,c,d,ep_u
    ok      src/core/MOM_CoriolisAdv.F90:709-714  SADOURNY75_ENERGY CAu stencil
    ok      src/core/MOM_CoriolisAdv.F90:716-720  SADOURNY75_ENSTRO CAu stencil
    ok      src/core/MOM_CoriolisAdv.F90:729-751  ROBUST_ENSTRO CAu
    ok      src/core/MOM_CoriolisAdv.F90:729-865  ROBUST_ENSTRO and WENO CAu (all three orders)
    ok      src/core/MOM_CoriolisAdv.F90:805-837  WENOVI5TH_PV_ENSTRO CAu
    ok      src/core/MOM_CoriolisAdv.F90:866-871  Arakawa & Lamb extra CAu terms (added before the clamp)
    ok      src/core/MOM_CoriolisAdv.F90:884-896  BOUND_CORIOLIS clamp on CAu
    ok      src/core/MOM_CoriolisAdv.F90:936-941  SADOURNY75_ENERGY CAv stencil
    ok      src/core/MOM_CoriolisAdv.F90:943-947  SADOURNY75_ENSTRO CAv stencil
    ok      src/core/MOM_CoriolisAdv.F90:1126-1139  BOUND_CORIOLIS clamp on CAv
    ok      src/core/MOM_CoriolisAdv.F90:1453-1880  fac_fn and the WENO reconstructions
    ok      src/core/MOM_CoriolisAdv.F90:2006-2018  BOUND_CORIOLIS parameter: help text, default False, schemes that switch it off
    ok      src/core/MOM_barotropic.F90:3050-3063  barotropic Sadourny Coriolis stencil
    ok      src/core/MOM_barotropic.F90:5766-5771  SADOURNY parameter and default
    ok      src/core/MOM_dynamics_unsplit.F90:459-480  unsplit last stage: h_av and the Coriolis call
    exit code 0
    ```

## Appendix C · Reading the Lean proofs, for people who don't use Lean { #lean-guide }

Lean is a programming language whose compiler checks mathematical proofs. If a file compiles, every <span class="kk">theorem</span> in it has been proved, for all inputs it covers, not just tested on a few. Here is how to read the block in [§3](#sec3).

1. **The grid.** `Idx` is the numbers 0, 1, 2 with wrap-round arithmetic, so the grid is 3 × 3 and periodic, like the tiny ocean but smaller. A field such as `q : Idx → Idx → α` is “a value of *q* at every grid point”; `α` stands for any kind of number in which +, − and × follow the usual rules (exact fractions or real numbers). Floating-point numbers do not quite follow those rules, so in the model these results hold up to rounding.
2. **The schemes, copied by hand.** `CAu4_energy` and `CAv4_energy` are the multiply-then-average formulas from MOM_CoriolisAdv.F90 (lines 711–713 and 938–940), multiplied by 4 to avoid fractions. `CAu8_enstro` and `CAv8_enstro` are the average-then-multiply ones (lines 718–719 and 945–946), multiplied by 8. Check 2a is what ties these hand copies to the real source text.
3. **The quantity being tested.** `keTendency` adds up, over all nine points, transport × Coriolis acceleration in both directions: the net work done by the Coriolis term. Zero means energy is kept. `enstrophyTendency_…` does the same job for enstrophy, using the curl of the accelerations and the change in thickness at the corners.
4. **A “for every flow” theorem.** `theorem sadourny_energy_conserves (q uh vh : Idx → Idx → α) : keTendency … = 0` reads: “for any *q* and any transports at every point, the net work of the multiply-then-average scheme is exactly zero”. The proof, `by simp [...]; grind`, first expands every definition into one long sum (`simp`), then lets Lean's automatic algebra show that all the terms cancel (`grind`). The theorem ending `_if_q_uniform` proves the same for the average-then-multiply scheme, but only when *q* is the same everywhere.
5. **A “here is a flow where it fails” theorem.** `∃ q uh vh …, keTendency … ≠ 0` reads: “there exist *q* and transports for which the net work is *not* zero”. The proof simply supplies one: *q* = 1 at a single corner, one east transport and one north transport equal to 1, and zero everywhere else, on whole numbers. `by decide` has Lean do the arithmetic and confirm the answer is not zero. The same pattern shows that the energy scheme does not keep enstrophy.

**Why a proof assistant on this page at all.** Most of this page was drafted by an AI model, and a fluent explanation can still be subtly wrong. Lean either accepts a proof or does not, however convincing the prose. What it does not check is that MOM6 computes these formulas, since they were typed into Lean by hand; that link comes from checks 3 (stencils quoted from the pinned source), 2a (the source text itself is run) and 2b (the released executable matches the hand formulas at every point of the tiny ocean).

**What the proofs do not cover.** They are about the hand-copied formulas on a 3 × 3 wrap-round grid with equal spacing. That grid is deliberately small, so that each sum over the grid has only nine terms for the proof assistant to expand; it is separate from the 8 × 8 tiny ocean the model was run on. They say nothing yet about the Arakawa schemes, `BOUND_CORIOLIS`, the fast solver, land, or time stepping (the separate claims at the top of the Lean file treat time stepping for a single water parcel). Larger grids and the real source text are covered by checks 2a and 2b.

## Appendix D · How each badge was checked { #checks }

Each badge on this page links here. Use your browser's back button, or the arrow, to return.

<div class="chk" id="chk-0" markdown>
<a class="b ok" href="#b-0">✔ 1 · Lean proof ↩</a> <span class="src">in the introduction</span>

<b>Check 1 · Lean proof.</b> A proof assistant has checked a mathematical statement about a formula. It cannot be talked into a false statement. Its limit: the formula was typed into Lean by hand, so check 2 is needed to tie it to the code.
</div>

<div class="chk" id="chk-1" markdown>
<a class="b ok" href="#b-1">✔ 2a · run from source text ↩</a> <span class="src">in the introduction</span>

<b>Check 2a · run from source text.</b> A script reads the assignment statements out of the Fortran file at the pinned commit, rewrites them mechanically as Python and runs them. Nothing is retyped by a person. Its limit: this is the source text, not the compiled model, on a wrap-around grid with uniform spacing and no land. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-2" markdown>
<a class="b ok" href="#b-2">✔ 2b · compiled code ↩</a> <span class="src">in the introduction</span>

<b>Check 2b · compiled code.</b> The released MOM6 executable was run on Gadi and its output reproduced by hand arithmetic. See Appendix A for exactly what was run.
</div>

<div class="chk" id="chk-3" markdown>
<a class="b ok" href="#b-3">✔ 3 · pinned source ↩</a> <span class="src">in the introduction</span>

<b>Check 3 · pinned source.</b> The claim was read from a file at a named commit, linked on the page. For the MOM6 code ranges an alarm script holds a checksum and fails if the lines change.
</div>

<div class="chk" id="chk-4" markdown>
<a class="b ph" href="#b-4">◻ 4 · model run ↩</a> <span class="src">in the introduction</span>

<b>Check 4 · model run.</b> Not done yet. Needs a MOM6 run on Gadi; see the run list in §6.
</div>

<div class="chk" id="chk-5" markdown>
<a class="b ph" href="#b-5">◻ 5 · exact solution ↩</a> <span class="src">in the introduction</span>

<b>Check 5 · exact solution.</b> Not done yet. Model output will be compared with a pen-and-paper solution.
</div>

<div class="chk" id="chk-6" markdown>
<a class="b wn" href="#b-6">✎ 6 · literature ↩</a> <span class="src">in the introduction</span>

<b>Check 6 · literature.</b> Not done yet. Written from memory or inferred; to be checked against the paper or textbook and cited.
</div>

<div class="chk" id="chk-24" markdown>
<a class="b ok" href="#b-24">✔ 3 · pinned source ↩</a> <span class="src">in What ACCESS-OM3 uses today</span>

<b>Read from the config files.</b> <code>MOM_input</code> on five branches of ACCESS-NRI/access-om3-configs, at the commits shown in the table, on 11 Nov 2026. Each value links to its line.<br><b>Limit.</b> Development branches move. These commits are fixed, but the alarm does not yet watch the config repo.
</div>

<div class="chk" id="chk-25" markdown>
<a class="b ok" href="#b-25">✔ 3 · pinned source ↩</a> <span class="src">in What ACCESS-OM3 uses today</span>

<b>Read from the parameter record.</b> <a href="https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/docs/MOM_parameter_doc.all#L4">SPLIT</a>, <a href="https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/docs/MOM_parameter_doc.all#L1662">SADOURNY</a> and <a href="https://github.com/ACCESS-NRI/access-om3-configs/blob/20e47a756ac4e33d065b92c4171b713595615261/docs/MOM_parameter_doc.all#L1706">LINEARIZED_BT_CORIOLIS</a> in <code>docs/MOM_parameter_doc.all</code> on release-MC_25km_jra_iaf at 20e47a7.<br><b>Limit.</b> Only the 25 km configuration was read for these three. The others are assumed to use the same defaults.
</div>

<div class="chk" id="chk-26" markdown>
<a class="b wn" href="#b-26">✎ 6 · literature ↩</a> <span class="src">in What ACCESS-OM3 uses today</span>

<b>An inference, not a finding.</b> The only evidence is that the setting is identical at every resolution. I believe it comes from GFDL’s OM4 configuration but have not checked. Someone who knows the configuration history could settle it.
</div>

<div class="chk" id="chk-13" markdown>
<a class="b ok" href="#b-13">✔ 1 · Lean proof ↩</a> <span class="src">in The full menu</span>

<b>Lean theorems.</b> <code>sadourny_energy_conserves</code>: zero net work for any q and any transports. <code>sadourny_energy_does_not_conserve_enstrophy</code>: an explicit counterexample. Both on a 3×3 wrap-around grid.
</div>

<div class="chk" id="chk-14" markdown>
<a class="b ok" href="#b-14">✔ 2a · run from source text ↩</a> <span class="src">in The full menu</span>

<b>Run from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L711-L713">lines 711–713</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L938-L940">lines 938–940</a>.</b> On random fields: energy change zero to round-off; enstrophy change about 1e-01 of the gross change.
</div>

<div class="chk" id="chk-15" markdown>
<a class="b ok" href="#b-15">✔ 1 · Lean proof ↩</a> <span class="src">in The full menu</span>

<b>Lean theorems.</b> <code>sadourny_enstro_conserves_enstrophy</code> for any q and transports; <code>sadourny_enstro_conserves_if_q_uniform</code> for energy; <code>sadourny_enstro_does_not_conserve_energy</code>, an explicit counterexample. All on a 3×3 wrap-around grid. <b>Assumption to note.</b> The enstrophy results assume the layer-thickness equation uses simple centred transports averaged to the corners. MOM6’s real continuity solver (PPM) and its area-weighted corner thickness are different, so in the full model enstrophy conservation is expected to be approximate, not exact. Only a model run (check 4) can show how close.
</div>

<div class="chk" id="chk-16" markdown>
<a class="b ok" href="#b-16">✔ 2a · run from source text ↩</a> <span class="src">in The full menu</span>

<b>Run from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L718-L719">lines 718–719</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L945-L946">lines 945–946</a>.</b> On random fields: enstrophy change zero to round-off; energy change about 5e-02 of the gross change. <b>Assumption to note.</b> The enstrophy results assume the layer-thickness equation uses simple centred transports averaged to the corners. MOM6’s real continuity solver (PPM) and its area-weighted corner thickness are different, so in the full model enstrophy conservation is expected to be approximate, not exact. Only a model run (check 4) can show how close.
</div>

<div class="chk" id="chk-17" markdown>
<a class="b ok" href="#b-17">✔ 2a · run from source text ↩</a> <span class="src">in The full menu</span>

<b>No proof yet; numerical only.</b> Coefficients a, b, c, d from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L565-L575">lines 565–575</a>, accelerations from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L726-L727">lines 726–727</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L953-L956">lines 953–956</a>. On random fields: energy change zero; enstrophy change 5e-03 for general flow and zero for non-divergent flow.
</div>

<div class="chk" id="chk-18" markdown>
<a class="b ok" href="#b-18">✔ 3 · pinned source ↩</a> <span class="src">in The full menu</span>

<b>Quoted from the source.</b> The description “Energy &amp; non-div. Enstrophy” is <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L37">line 37</a> of MOM_CoriolisAdv.F90.
</div>

<div class="chk" id="chk-19" markdown>
<a class="b ok" href="#b-19">✔ 2a · run from source text ↩</a> <span class="src">in The full menu</span>

<b>No proof yet; numerical only.</b> Coefficients from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L577-L584">lines 577–584</a>, accelerations from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L726-L727">lines 726–727</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L953-L956">lines 953–956</a>, extra terms from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L869-L870">lines 869–870</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1111-L1112">lines 1111–1112</a>. On random fields: energy and enstrophy change both zero to round-off.
</div>

<div class="chk" id="chk-20" markdown>
<a class="b ok" href="#b-20">✔ 3 · pinned source ↩</a> <span class="src">in The full menu</span>

<b>Quoted from the source.</b> The description “Energy &amp; Enstrophy” is <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L40">line 40</a> of MOM_CoriolisAdv.F90.
</div>

<div class="chk" id="chk-21" markdown>
<a class="b ok" href="#b-21">✔ 3 · pinned source ↩</a> <span class="src">in The full menu</span>

<b>Name and description only.</b> Quoted from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L41">line 41</a>. The blending code is at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L586-L636">lines 586–636</a>. Nothing about its behaviour has been tested.
</div>

<div class="chk" id="chk-22" markdown>
<a class="b ok" href="#b-22">✔ 3 · pinned source ↩</a> <span class="src">in The full menu</span>

<b>Name and description only.</b> “Pseudo-enstrophy scheme” is <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L38">line 38</a>; the code is at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L756">lines 729–756</a>, and its comment there says "an enstrophy conserving scheme robust to vanishing layers". Its formula has been checked against the model in the tiny ocean (check 2b, with estimated inputs); nothing about its behaviour in a flow has been tested.
</div>

<div class="chk" id="chk-23" markdown>
<a class="b wn" href="#b-23">✎ 6 · literature ↩</a> <span class="src">in The full menu</span>

<b>Not checked.</b> The names are at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L42-L44">lines 42–44</a>. “Rebuilt from several corners, leaning upstream” is read from the code and checked against the model in the tiny ocean (check 2b). “Smooths on purpose” is my general understanding of upwind WENO schemes, not something read from this code or a paper.
</div>

<div class="chk" id="chk-49" markdown>
<a class="b ok" href="#b-49">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>Generated, not drawn.</b> The figure is produced by the page build from the model output file (PV and vh at the end of the step) and the input thickness file. The numbers on it are the ones in the table below.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-50" markdown>
<a class="b ok" href="#b-50">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>Checked with estimated inputs.</b> Same runs and same comparison as the other schemes, with the formula written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L751">lines 729–751</a>. This scheme also reads the layer thickness and the velocity directly, and MOM6 calls it in the last stage of the step with the thickness averaged over the step and the stage velocity (MOM_dynamics_unsplit.F90, lines 459–480), which the run does not save. The check uses the mean of the start state (the input thickness file, 0.1 m/s) and the saved end state instead. With that estimate the hand value agrees with the model to 9e-10 of the largest value at all 64 u-points; with the end state alone it is 2 × 10⁻⁶. The remaining gap is the estimate, not the formula, but it is not a match to rounding like the other schemes.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Running the schemes in MOM6: a tiny ocean, one step</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-7" markdown>
<a class="b ok" href="#b-7">✔ 1 · Lean proof ↩</a> <span class="src">in What is proved about them</span>

<b>What Lean checked here.</b> Five theorems about the two stencils on a 3×3 wrap-around grid, for any values of q and the transports: the energy scheme does zero net work; the enstrophy scheme does zero net work when q is uniform, with an explicit counterexample when it is not; the enstrophy scheme keeps enstrophy; and a counterexample showing the energy scheme does not.<br><b>Limits.</b> 3×3 grid, uniform spacing, no land, exact arithmetic. The Lean definitions were typed by hand from the quoted lines and are compared with them by eye; generating them from the source automatically is still to do. The full Lean file is in the appendix. <b>Assumption to note.</b> The enstrophy results assume the layer-thickness equation uses simple centred transports averaged to the corners. MOM6’s real continuity solver (PPM) and its area-weighted corner thickness are different, so in the full model enstrophy conservation is expected to be approximate, not exact. Only a model run (check 4) can show how close.
</div>

<div class="chk" id="chk-8" markdown>
<a class="b ok" href="#b-8">✔ 2a · run from source text ↩</a> <span class="src">in What is proved about them</span>

<b>How the hand copies were tied to the code.</b> The two formulas were also typed into Python. That copy was compared with the statements read directly from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L711-L713">lines 711–713</a>, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L718-L719">lines 718–719</a>, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L938-L940">lines 938–940</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L945-L946">lines 945–946</a> on a 12×12 grid of random numbers. Largest difference: exactly 0.<br><b>Limit.</b> This ties the Python copy to the source. The Lean copy is a separate hand copy of the same lines. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-48" markdown>
<a class="b ok" href="#b-48">✔ 2b · compiled code ↩</a> <span class="src">in Four schemes in one picture</span>

<b>What was run.</b> The released ACCESS-OM3 MOM6 executable (access-om3/2026.05.004, MOM6 commit d11a149) on Gadi, one 1 s step of an 8×8 one-layer ocean, once per scheme, with no clamp, no viscosity and no fast solver. Diagnostics were written at full precision at the end of the step: <code>PV</code>, <code>vh</code>, <code>uh</code>, <code>CAu</code>, <code>gKEu</code>.<br><b>How it was checked.</b> A script applies the formula for each scheme, written from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L564-L584">lines 564–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L709-L727">lines 709–727</a> (for ROBUST_ENSTRO and the WENO schemes, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L729-L865">lines 729–865</a> with the reconstructions at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L1453-L1880">lines 1453–1880</a>), to the model's own <code>PV</code> and <code>vh</code>, at every u-point, and compares with <code>CAu − gKEu</code>. Largest relative difference about 4e-16 for every scheme except ROBUST_ENSTRO, whose inputs have to be estimated (its own entry explains).<br><b>Why the numbers line up.</b> In this time-stepping mode the model calls the Coriolis routine three times per step; <code>CAu</code>, <code>PV</code> and <code>vh</code> are all written from the third call (MOM_dynamics_unsplit.F90, <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L479-L481">the third call</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_unsplit.F90#L535-L536">the output</a>). That they match to rounding confirms it.<br><b>Limits.</b> Uniform grid, no land, one layer, uniform northward flow, so relative vorticity is almost zero. The clamp and the fast solver were off. The formula script is a hand copy of the Fortran; agreement to 1e-16 at 64 points is what ties it to the code. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-9" markdown>
<a class="b ok" href="#b-9">✔ 2a · run from source text ↩</a> <span class="src">in Four schemes in one picture</span>

<b>The shares were measured, not typed.</b> The script runs the statements from <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L565-L584">lines 565–584</a> and <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L711-L727">lines 711–727</a> with one corner's q set to 1 and one transport set to 1, everything else 0, and reads off the result. The figure is drawn from those numbers. The script refuses to draw a panel unless its shares total exactly ¼.<br><b>Limit.</b> Source text on a uniform wrap-around grid, not the compiled model. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-10" markdown>
<a class="b ok" href="#b-10">✔ 3 · pinned source ↩</a> <span class="src">in Four schemes in one picture</span>

<b>Pinned.</b> The line ranges the script reads are recorded with a checksum at commit d11a149. The alarm script reports nine ranges unchanged today, and catches a deliberate one-character change.
</div>

<div class="chk" id="chk-11" markdown>
<a class="b ok" href="#b-11">✔ 2a · run from source text ↩</a> <span class="src">in Four schemes in one picture</span>

<b>How each number was made.</b> The scheme's statements were read from the source and run on a 12×12 wrap-around grid with random q and random transports. Energy change is the sum of transport × acceleration over the grid, divided by the sum of absolute values. Enstrophy change uses the curl of the accelerations and the thickness equation averaged to the corners. For the last column the transports come from a streamfunction, so they have no divergence.<br><b>Limit.</b> One random draw per scheme; a proof (check 1) exists only for the two Sadourny schemes. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-12" markdown>
<a class="b ph" href="#b-12">◻ 4 · model run ↩</a> <span class="src">in Four schemes in one picture</span>

<b>Not done.</b> These schemes switch behaviour with flow direction and layer thickness, so a share diagram does not apply. Needs a diagram design and MOM6 runs. <b>Assumption to note.</b> The enstrophy results assume the layer-thickness equation uses simple centred transports averaged to the corners. MOM6’s real continuity solver (PPM) and its area-weighted corner thickness are different, so in the full model enstrophy conservation is expected to be approximate, not exact. Only a model run (check 4) can show how close.
</div>

<div class="chk" id="chk-27" markdown>
<a class="b wn" href="#b-27">✎ 6 · literature ↩</a> <span class="src">in Rung 1 · A wind-driven gyre</span>

<b>From memory.</b> The standard Munk boundary-layer width. To be checked against a textbook and cited.
</div>

<div class="chk" id="chk-28" markdown>
<a class="b ok" href="#b-28">✔ 4 · model run ↩</a> <span class="src">in Rung 1 · A wind-driven gyre</span>

<b>Run.</b> Eight MOM6 runs on Gadi, 13 Nov: no rotation, uniform rotation, and the six schemes with f changing with latitude; closed 2000 km basin, 25 km grid, 180 days, released ACCESS-OM3 executable. The figure below is drawn from them. (Original plan: set L1 in §6.)
</div>

<div class="chk" id="chk-29" markdown>
<a class="b ph" href="#b-29">◻ 5 · exact solution ↩</a> <span class="src">in Rung 1 · A wind-driven gyre</span>

<b>Not done.</b> The boundary-current width in the runs will be measured and compared with the formula.
</div>

<div class="chk" id="chk-30" markdown>
<a class="b ph" href="#b-30">◻ 4 · model run ↩</a> <span class="src">in Rung 2 · A vortex that should sit still</span>

<b>Not run.</b> Six MOM6 runs, set L2 in §7. The case does not exist yet and must be built.
</div>

<div class="chk" id="chk-31" markdown>
<a class="b ph" href="#b-31">◻ 5 · exact solution ↩</a> <span class="src">in Rung 2 · A vortex that should sit still</span>

<b>Not done.</b> Each run’s sea level will be compared with its own starting state. Care needed: the starting state must be balanced on the grid, not just on paper, or the test measures the set-up instead of the scheme.
</div>

<div class="chk" id="chk-32" markdown>
<a class="b wn" href="#b-32">✎ 6 · literature ↩</a> <span class="src">in Rung 3 · A slow planetary wave</span>

<b>From memory.</b> The standard Rossby-wave dispersion relation. To be checked against a textbook and cited.
</div>

<div class="chk" id="chk-33" markdown>
<a class="b ph" href="#b-33">◻ 4 · model run ↩</a> <span class="src">in Rung 3 · A slow planetary wave</span>

<b>Not run.</b> Six MOM6 runs, set L3 in §7. The case does not exist yet and must be built.
</div>

<div class="chk" id="chk-34" markdown>
<a class="b ph" href="#b-34">◻ 5 · exact solution ↩</a> <span class="src">in Rung 3 · A slow planetary wave</span>

<b>Not done.</b> Wave speed measured from the runs will be compared with the formula.
</div>

<div class="chk" id="chk-35" markdown>
<a class="b ok" href="#b-35">✔ 4 · model run ↩</a> <span class="src">in 5 · The main experiment: a jet that breaks into eddies</span>

<b>Partly run.</b> Versions A (10 km) and B (40 km), six schemes each, 400 days, 13 Nov. Version C (layer thinning at a ridge) is not built yet. (Sets J-A, J-B and J-C in §7.) The case does not exist yet and must be built.
</div>

<div class="chk" id="chk-36" markdown>
<a class="b wn" href="#b-36">✎ 6 · literature ↩</a> <span class="src">in Three versions, one for each known difficulty</span>

<b>From memory.</b> My recollection of what Arakawa &amp; Hsu (1990) set out to do. Not checked against the paper.
</div>

<div class="chk" id="chk-37" markdown>
<a class="b ok" href="#b-37">✔ 4 · model run ↩</a> <span class="src">in Three versions, one for each known difficulty</span>

<b>Partly run.</b> Filled for versions A and B from the 13 Nov jet runs; version C is still to come.
</div>

<div class="chk" id="chk-38" markdown>
<a class="b ok" href="#b-38">✔ 4 · model run ↩</a> <span class="src">in Does the fast solver change the answer?</span>

<b>Run.</b> Eight MOM6 runs with SPLIT = True, 13 Nov: the six schemes, SADOURNY flipped, and BOUND_CORIOLIS on (the OM3 combination). Set J-split in §7.
</div>

<div class="chk" id="chk-39" markdown>
<a class="b ok" href="#b-39">✔ 3 · pinned source ↩</a> <span class="src">in 7 · Run list for Gadi</span>

<b>Found in the source.</b> Each name appears in a <code>register_diag_field</code> call: PV, RV, gKEu, gKEv, rvxu, rvxv at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_CoriolisAdv.F90#L2062-L2077">lines 2062–2077</a>; CAu, CAv, uh, vh at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/core/MOM_dynamics_split_RK2.F90#L1717-L1726">lines 1717–1726</a>; KE_Coradv at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/diagnostics/MOM_diagnostics.F90#L2023">line 2023</a>; h at <a href="https://github.com/ACCESS-NRI/MOM6/blob/d11a149ccba676d524312328f7eb62560a156dc3/src/diagnostics/MOM_diagnostics.F90#L1905">line 1905</a>.<br><b>Limit.</b> That a diagnostic is registered does not prove it is filled correctly in every time-stepping mode. The first test run will show.
</div>

<div class="chk" id="chk-40" markdown>
<a class="b ph" href="#b-40">◻ 4 · model run ↩</a> <span class="src">in 7 · Run list for Gadi</span>

<b>Not done.</b> The vortex, wave and jet version C cases need starting states and settings designed, then test runs.
</div>

<div class="chk" id="chk-41" markdown>
<a class="b ok" href="#b-41">✔ 1 · Lean proof ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 1 · Lean proof.</b> A proof assistant has checked a mathematical statement about a formula. It cannot be talked into a false statement. Its limit: the formula was typed into Lean by hand, so check 2 is needed to tie it to the code.
</div>

<div class="chk" id="chk-42" markdown>
<a class="b ok" href="#b-42">✔ 2a · run from source text ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 2a · run from source text.</b> A script reads the assignment statements out of the Fortran file at the pinned commit, rewrites them mechanically as Python and runs them. Nothing is retyped by a person. Its limit: this is the source text, not the compiled model, on a wrap-around grid with uniform spacing and no land. The scripts and their output are in the appendix.
</div>

<div class="chk" id="chk-43" markdown>
<a class="b ok" href="#b-43">✔ 2b · compiled code ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 2b · compiled code.</b> The released MOM6 executable was run on Gadi and its output reproduced by hand arithmetic. See Appendix A for exactly what was run.
</div>

<div class="chk" id="chk-44" markdown>
<a class="b ok" href="#b-44">✔ 3 · pinned source ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 3 · pinned source.</b> The claim was read from a file at a named commit, linked on the page. For the MOM6 code ranges an alarm script holds a checksum and fails if the lines change.
</div>

<div class="chk" id="chk-45" markdown>
<a class="b ph" href="#b-45">◻ 4 · model run ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 4 · model run.</b> Not done yet. Needs a MOM6 run on Gadi; see the run list in §6.
</div>

<div class="chk" id="chk-46" markdown>
<a class="b ph" href="#b-46">◻ 5 · exact solution ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 5 · exact solution.</b> Not done yet. Model output will be compared with a pen-and-paper solution.
</div>

<div class="chk" id="chk-47" markdown>
<a class="b wn" href="#b-47">✎ 6 · literature ↩</a> <span class="src">in 8 · Guiding principles: every claim gets its own check</span>

<b>Check 6 · literature.</b> Not done yet. Written from memory or inferred; to be checked against the paper or textbook and cited.
</div>
