import sys,json; sys.path.insert(0,'scripts'); sys.path.insert(0,'.')
from pathlib import Path
import aero_tables as A, control, numpy as np
from isa import isa
R=Path('results_pc/runs'); m=1.4
def rows(names,craft):
    out=[]
    for n in names:
        s=json.loads((R/n/'summary.json').read_text()); r=s['input_row']; T,p,rho,a,mu=isa(A.REF['_altitude_m']['1.40']); skin=json.loads(Path('meshes',s['mesh'].replace('.su2','.json')).read_text())['aircraft_skin_m2']
        cf=A.friction.drag_coefficient(A.parts_for(craft,r,skin),m,T,rho*m*a/mu,A.AREA,60 if craft=='Oblique' else 0)
        out.append(dict(alpha_deg=float(r['alpha_deg']),CL=s['CL'],CD_euler=s['CD'],CD_friction=cf,beta=float(r.get('beta_deg') or 0),folder=R/n))
    return out
b=rows(['P_Baseline_M1.40_A+0_coarse','P_Baseline_M1.40_A+2_coarse','P_Baseline_M1.40_A+2_B+2_coarse'],'Baseline')
cg=control.centre_of_gravity(control.Condition([r['folder'] for r in b if not r['beta']])); qb,fin=control.balanced_rows(b,cg=cg)
o='P_Oblique_AR8_P50_S60_M1.40_A+%d_coarse%s'
P=isa(A.REF['_altitude_m']['1.40'])[1]
for lab,q in (('original',qb),('unshaped',control.balanced_rows(rows([o%(0,''),o%(2,'')],'Oblique'),fin,cg)[0]),('shaped',control.balanced_rows(rows([o%(0,'_shaped'),o%(2,'_shaped')],'Oblique'),fin,cg)[0])):
    for mass in (11340,11590):
        need=mass*9.80665/(.7*P*m*m*A.AREA); L=[r['CL'] for r in q]; f=(need-L[0])/(L[1]-L[0]); D=q[0]['CD_euler']+f*(q[1]['CD_euler']-q[0]['CD_euler'])
        print(lab,mass,'need',round(need,4),'angle',round(2*f,2),'pressure+balance',round(D,5),'friction',round(q[0]['CD_friction'],5),'total',round(D+q[0]['CD_friction'],5),'share',[r['largest_surface_share'] for r in q],'CDbal',[r['CD_balance'] for r in q])
import math
print('--- balance worked out at each angle, mass 11340')
for lab,names,craft in (('original',['P_Baseline_M1.40_A+0_coarse','P_Baseline_M1.40_A+2_coarse'],'Baseline'),('unshaped',[o%(0,''),o%(2,'')],'Oblique'),('shaped',[o%(0,'_shaped'),o%(2,'_shaped')],'Oblique')):
    q=rows(names,craft); k=control.balanced_rows(q,fin,cg)[1]; need=11340*9.80665/(.7*P*m*m*A.AREA); best=None
    for x in np.linspace(0,2,81):
        bb=k.balance(math.radians(x)); t=x/2; CL=q[0]['CL']+t*(q[1]['CL']-q[0]['CL']); CD=q[0]['CD_euler']+t*(q[1]['CD_euler']-q[0]['CD_euler'])
        e=(abs(CL+bb['CL_change']-need),x,CD,bb['CD_change'],q[0]['CD_friction'],CD+bb['CD_change']+q[0]['CD_friction'],bb['largest_share'],CL)
        best=min(best,e) if best else e
    print(lab,[round(float(v),5) for v in best])
