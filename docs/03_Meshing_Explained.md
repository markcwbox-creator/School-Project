# Meshing, explained for this project

## 1. Why a mesh exists at all

A CFD solver like SU2 can't solve the flow equations everywhere at once. Instead it:

1. splits the air around the aircraft into many small cells (the **mesh**),
2. stores one set of numbers per cell: density, velocity (3 parts) and energy, plus turbulence for RANS,
3. makes the mass, momentum and energy flowing *in* and *out* of each cell balance. This is the **finite-volume method**.

The answer is only as good as the cells. Where the flow changes quickly (leading edges, shock waves, the thin layer of air stuck to the skin), cells must be small. Where nothing happens (far away from the plane), cells can be huge. **Meshing is deciding where the small cells go.**

Cell count drives cost almost linearly. Halving the cell size everywhere gives 2³ = **8× the cells** in 3D, and about 8–10× the run time. That's why sizing rules matter.

## 2. The pieces of a mesh

| Piece | What it is | In this project |
|---|---|---|
| **Geometry (CAD)** | the exact surfaces (STEP file) | C608 body + oblique wing |
| **Surface mesh** | triangles covering the aircraft skin | made first; sets how well curves like the leading edge are captured |
| **Volume mesh** | 3D cells filling the air between the skin and the far boundary | tetrahedra (Euler), prisms + tetrahedra (RANS) |
| **Far-field boundary** | the outer edge of the box/sphere of air | SU2 marker `MARKER_FAR`: freestream conditions are applied there |
| **Wall boundary** | the aircraft skin | Euler: `MARKER_EULER` (flow slides along). RANS: `MARKER_HEATFLUX` (flow sticks, no-slip) |
| **Markers / physical groups** | names on groups of faces | made in Gmsh as "Physical Groups". SU2 reads the names |

### Cell shapes
- **Tetrahedra (4 faces):** fill any shape automatically. Gmsh makes these easily. Used for the main air volume.
- **Prisms (triangle stretched upward):** thin, flat cells stacked on the skin to capture the boundary layer. Needed for RANS.
- **Hexahedra (bricks):** most accurate per cell, but hard to generate automatically around a full aircraft. We won't use them.

## 3. Euler mesh vs RANS mesh (your medium vs high tier)

**Euler (medium tier)** ignores viscosity, so there's no boundary layer. The mesh only has to capture:
- the shape (curvature) of the surface, especially leading and trailing edges,
- shock waves (sudden jumps in pressure) near the aircraft.

Friction drag is then added separately with a textbook estimate (OpenVSP's Parasite Drag tool: flat-plate skin friction × form factor × wetted area).

**RANS (high tier)** includes viscosity and a turbulence model (Spalart–Allmaras). Here the air at the skin has zero velocity, and within a few millimetres it climbs to full speed: the **boundary layer**. To resolve it you need:
- a **first cell** that is extremely thin. Measured in "wall units" this is **y⁺ ≈ 1**. For your cruise point (Mach 1.4, 16,800 m) `scripts/isa.py` gives about **6 µm** (0.006 mm) for a 1 m reference length,
- then **25–40 prism layers**, each about 1.15–1.2× thicker than the one below, until they're as thick as the boundary layer (~1.7 cm at 1 m from the leading edge).

That's why a RANS mesh has 3–10× more cells than an Euler mesh of the same aircraft.

### What is y⁺?
y⁺ = (distance from wall) × (friction velocity) / (kinematic viscosity). It's the height of a cell measured in the natural length scale of the boundary layer. The Spalart–Allmaras model is built to work down to the wall when y⁺ ≲ 1. You can't know y⁺ exactly before running, so you:
1. estimate it with a flat-plate formula (that's what `isa.py` does),
2. run SU2,
3. check the `Y_PLUS` field in `surface_flow.csv`. **PROPOSED pass rule:** y⁺ ≤ 1 on at least 95 % of the wetted surface.

## 4. Sizing rules: where the small cells go

These are **PROPOSED** starting values in fractions of the local wing chord *c*. You'll tune them with the refinement study (section 6). For your report, cite them as "starting values from common practice, verified by the grid-convergence study". The study is what makes them defensible.

| Region | Euler surface cell size | Why |
|---|---|---|
| Wing leading edge | 0.2–0.5 % *c* | the flow turns sharply around the nose; too-coarse cells smear the suction peak |
| Wing trailing edge | 0.5 % *c* | flow leaves the wing here; sets the lift (Kutta condition) |
| Wing mid-chord | 1–2 % *c* | flow changes slowly |
| Wing tips | 0.5 % *c* | tip vortex starts here |
| Fuselage | 0.5–2 % of fuselage length, finer at the nose and wing junction | |
| Far field | about one aircraft length | nothing happens out there |
| Volume growth rate | each cell at most 1.15–1.2× its neighbour | fast jumps in size create numerical error |
| Far-field distance | PROPOSED ~20 aircraft lengths (sphere) | subsonic disturbances travel in every direction, so the boundary must be far enough not to disturb the result. Supersonic cases could use a smaller box, but one domain for all Mach numbers keeps meshes comparable |

**Oblique wing = no symmetry.** A normal aircraft is mirror-symmetric, so you could mesh only half and save 50 %. The oblique wing is asymmetric, so it needs a **full-span** mesh. The baseline C608 could use a half mesh, but **PROPOSED:** mesh it full-span too, so both aircraft are meshed with identical rules (a cleaner control).

**Sweep in Gmsh, not in OpenVSP.** Each AR/pivot wing is exported once, unswept. Gmsh rotates it about the vertical axis through the pivot (`gmsh.model.occ.rotate`) for each sweep angle. That gives one CAD file per wing instead of one per wing per sweep, and identical sizing rules at every sweep.

## 5. Mesh quality: how to tell a bad mesh

Gmsh reports these. **PROPOSED** thresholds:

| Metric | Meaning | Reject the mesh if |
|---|---|---|
| Minimum scaled Jacobian / "minSICN" | is the cell turned inside-out or flattened? | any cell ≤ 0 (inverted); more than 0.1 % of cells < 0.1 |
| Aspect ratio (tets) | long thin tets are bad (prisms are *meant* to be thin) | > 50 for tetrahedra |
| Size jump to a neighbour | sudden growth | > 1.3 |

SU2 also prints warnings for bad cells when it starts. Read them.

## 6. The refinement study: proving the mesh is good enough (rubric: ≥ 3 levels)

You make the **same mesh three times**. Every size rule is multiplied by one factor (Gmsh option `Mesh.MeshSizeFactor`):

| Level | Size factor | Cells (approx.) | Use |
|---|---|---|---|
| L1 coarse | 1.4 | N / 2.7 | convergence study only |
| L2 medium | 1.0 | N | **production runs (Tier 2)** |
| L3 fine | 0.714 | 2.7 N | convergence study, Tier-3 spot checks |

The refinement ratio is r = 1.4 (cell size). Using one factor for everything keeps the meshes "systematically refined", which the method below assumes.

Then you apply the **Grid Convergence Index (GCI)** method (Roache, 1994, and Celik et al., 2008, *J. Fluids Eng.* 130(7) – the standard procedure). With f₁ = fine, f₂ = medium, f₃ = coarse results for, e.g., drag:

1. **Observed order of accuracy:** p = ln[(f₃ − f₂)/(f₂ − f₁)] / ln r. SU2's 2nd-order scheme should give p ≈ 1–2. A wildly different p means you aren't in the "asymptotic range" (the meshes are too coarse).
2. **Error band on the medium mesh:** GCI₂₃ = 1.25 · |(f₂ − f₃)/f₂| / (r^p − 1)
3. **Error band on the fine mesh:** GCI₁₂ = 1.25 · |(f₁ − f₂)/f₁| / (r^p − 1)
4. **Asymptotic check:** GCI₂₃ / (r^p · GCI₁₂) ≈ 1.

**PROPOSED pass criteria** (gate G3): GCI on the L2 mesh ≤ **2 % for CL** and ≤ **5 % for CD**, with the asymptotic ratio between 0.9 and 1.1. If it fails, L3 becomes the production mesh and a finer L4 is added.

**Why this matters for your stats:** the GCI is your **mesh uncertainty**. It goes straight into the Monte Carlo error bars on fuel (step 14). Without it you can't say how sure you are.

## 7. How a Gmsh script for this project is structured

```python
import gmsh
gmsh.initialize()
gmsh.option.setNumber("General.NumThreads", 1)            # 1 thread = repeatable meshes
gmsh.model.occ.importShapes("geometry/C608_body.step")    # STEP -> CAD in Gmsh
wing = gmsh.model.occ.importShapes("geometry/OW_AR09.5_P50.step")
gmsh.model.occ.rotate(wing, xp, yp, zp, 0, 0, 1, sweep_rad)   # sweep about the pivot axis
aircraft = gmsh.model.occ.fuse(body, wing)                # one watertight solid
far = gmsh.model.occ.addSphere(xc, yc, zc, 20 * L_body)   # far-field sphere
air = gmsh.model.occ.cut([(3, far)], aircraft)            # air = sphere minus aircraft
gmsh.model.occ.synchronize()
# name the boundaries so SU2 can find them
gmsh.model.addPhysicalGroup(2, aircraft_faces, name="aircraft")
gmsh.model.addPhysicalGroup(2, sphere_faces,  name="farfield")
gmsh.model.addPhysicalGroup(3, [air_volume],  name="fluid")
# size fields: Distance from leading/trailing edges -> Threshold (small near, large far)
# ... plus Mesh.MeshSizeFromCurvature for curved surfaces
gmsh.option.setNumber("Mesh.MeshSizeFactor", 1.0)         # 1.4 / 1.0 / 0.714 for L1 / L2 / L3
gmsh.model.mesh.generate(3)
gmsh.model.mesh.optimize("Netgen")
gmsh.write("meshes/OW_AR09.5_P50_S45_L2.su2")             # Gmsh writes SU2 format directly
gmsh.finalize()
```

The real script comes after open questions Q1, Q2 and Q5 are answered, because it needs the actual geometry files.

## 8. Known hard parts (be honest about these in your report)

1. **Prism layers in 3D with Gmsh.** Gmsh's automatic `BoundaryLayer` field is mainly for 2D. In 3D you extrude layers from the surface mesh (`extrudeBoundaryLayer`), which can struggle at sharp trailing edges and at wing–body corners. **Plan:** test on the ONERA M6 wing first, the simplest case. Fallbacks: (a) use SU2's ready-made ONERA M6 RANS mesh for validation, (b) use SU2 **wall functions**, which allow y⁺ ≈ 30–100 and much easier prism layers.
2. **Dirty CAD.** STEP files from workshops often have tiny gaps and slivers. Gmsh's `Geometry.OCCFixDegenerated`, `OCCFixSmallEdges`, `OCCFixSmallFaces` and `OCCSewFaces` heal most of them. FreeCAD can fix the rest.
3. **The engine inlet/nozzle.** An open inlet needs special boundary conditions. **PROPOSED:** close (fair over) the inlet and nozzle on *both* aircraft the same way. That shifts absolute drag but not the difference between them, which is what you measure.
4. **The wing–body gap at the pivot.** A real oblique wing sits on a pivot above or inside the fuselage. In CFD it has to be fused into one watertight shape, and how it meets the body changes the drag. This needs a design decision (open question Q6).

## 9. Words to know

- **Cell / element**: one small volume of air.
- **Node / vertex**: a corner point of cells.
- **Structured vs unstructured**: brick grids in neat rows vs free-form tets. We use unstructured (Gmsh).
- **Convergence (iterative)**: the solver's residuals stop changing. This is different from **mesh convergence** (the answer stops changing as cells shrink).
- **Residual**: how badly the equations are still unbalanced. Watch it drop on a log scale in `history.csv`.
- **CFL number**: how big a pseudo-time step the solver takes. Bigger is faster but can blow up.
