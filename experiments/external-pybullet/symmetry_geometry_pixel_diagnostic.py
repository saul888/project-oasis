"""Post-protocol diagnostic ONLY: reproduce a held-out true-cell exclusion.
Uses evaluator object geometry/pose, never part of policy. Test a one-pixel
halo as a possible mitigation; do not claim it validates the footprint model.
"""
import argparse,json
from pathlib import Path
import numpy as np
import pybullet as p
from symmetry_geometry_probe import ViewWorld,replace,PARK,cameras,render
from symmetry_geometry import CENTERS,HALF,CORNERS,DEPTH_PAD,NPIX,project_box_free

def run():
    w=ViewWorld(65060,'static','extent-adaptive')
    try:
        x,y=w.cfg['initial'][:2];replace(w,'rotated',(x,y))
        p.resetBasePositionAndOrientation(w.marker,[.48,.20,.001],[0,0,0,1]);w.fingers(.04);w.move(PARK)
        proj,views,mats=cameras();v0=render(proj,views[0],mats[0],w.cfg['color'],(0,0),(0,0));v4=render(proj,views[4],mats[4],w.cfg['color'],(0,0),(0,0))
        xyz,q=p.getBasePositionAndOrientation(w.obj);xyz=np.array(xyz);R=np.array(p.getMatrixFromQuaternion(q)).reshape(3,3)
        c=CENTERS[np.all(abs(CENTERS-xyz[:2])<=HALF+1e-9,axis=1)][0]
        # 9x9 min is a conservative dilation of the original 7x7 min image.
        z=np.pad(v4['mind'],1,constant_values=-np.inf)
        halo=np.minimum.reduce([z[i:i+NPIX,j:j+NPIX] for i in range(3) for j in range(3)])
        rows=[]
        for v in v0['witnesses']:
            if not project_box_free(c[None],v,mats[4],v4['mind'])[0]:continue
            local=R.T@(v-xyz);near=np.clip(local,-.025,.025)
            occupied=R@near+xyz;reflected=R@(near*np.array([-1,-1,1]))+xyz
            qq=np.r_[2*c-v[:2],v[2]];cl=(qq+CORNERS)@mats[4][:,:3].T+mats[4][:,3]
            pix=np.stack(((cl[:,0]/cl[:,3]+1)*NPIX/2,(1-cl[:,1]/cl[:,3])*NPIX/2),axis=1)
            lo=np.floor(pix.min(0)).astype(int);hi=np.floor(pix.max(0)).astype(int);mid=(lo+hi)//2
            rp=mats[4]@np.r_[reflected,1.]
            xy=[(rp[0]/rp[3]+1)*NPIX/2,(1-rp[1]/rp[3])*NPIX/2]
            rows.append(dict(witness=v.tolist(),object_local=local.tolist(),occupied_point=occupied.tolist(),point_error=(v-occupied).tolist(),
                actual_reflected_point=reflected.tolist(),actual_reflected_pixel=xy,actual_reflected_depth=float(rp[3]),
                reflected_point_inside_uncertainty_box=bool(np.all(reflected>=qq+CORNERS.min(0)-1e-9)&np.all(reflected<=qq+CORNERS.max(0)+1e-9)),
                projection_pixel_lo=lo.tolist(),projection_pixel_hi=hi.tolist(),window_min_depth=float(v4['mind'][mid[1],mid[0]]),
                box_max_depth_plus_pad=float(cl[:,3].max()+DEPTH_PAD),halo_min_depth=float(halo[mid[1],mid[0]]),
                frozen_excludes=True,halo_excludes=bool(project_box_free(c[None],v,mats[4],halo)[0])))
        assert rows and all(x['reflected_point_inside_uncertainty_box'] for x in rows)
        return dict(seed=65060,shape='rotated',phase=0,source_view=0,depth_view=4,truth=xyz.tolist(),true_cell=c.tolist(),offending_witnesses=rows,
            explanation="Projected true occupied corner is inside the reflected box, but sampled depth neighborhood reports background. Pixel-footprint free-volume contract fails; halo tested only on this inspected case.")
    finally:w.close()
if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('--output',required=True);a=arg.parse_args()
    d=run();Path(a.output).write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
