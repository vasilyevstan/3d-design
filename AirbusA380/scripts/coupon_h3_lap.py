"""Section 16.1v: hull-side forward strip and zero-gap hidden lap.
Only the fixed side strip changes ownership. The leaf is not extended,
lowered independently, or cut; its forward end sets the module bed plane.
"""
import numpy as np
import manifold3d as md
from coupon_door_seam import bottom,panels

def pieces(dz):
    p,u,leaf,fixed,_=panels(3.04,10.40,dz,False,True,.15)
    sf=(np.array([3.04,2.75,bottom(3.04,2.75,dz)])-p)@u
    c=p@u+sf
    hull=fixed.trim_by_plane(-u,-c);module=fixed.trim_by_plane(u,c)
    # Translate an oversized blank first: +.32 world Z shifts its aft edge
    # forward in axial coordinates. Final cap is cut to exactly +1.01.
    slab=fixed.trim_by_plane(-u,-c-1.30).trim_by_plane(u,c-.15)
    stock=slab^md.Manifold.cube((7,.28,8)).translate((0,3.04,8))
    lap=(stock.translate((0,0,.32))-fixed).trim_by_plane(u,c-.14).trim_by_plane(-u,-c-1.01)
    # Do not let a stray small sliver satisfy the contact row.
    def area(g):return (g.surface_area()+lap.surface_area()-(lap+g).surface_area())/2
    contact=[]
    for lo,hi in [(0,.02),(.99,1.01)]:
        contact.append(area(module.trim_by_plane(u,c+lo).trim_by_plane(-u,-c-hi)))
    assert len(lap.decompose())==1 and min(contact)>1e-4 and area(hull)>.03
    assert (module^lap).volume()<1e-7
    return c,hull+lap,lap,dict(bed_s=sf,bond_axial_length=1.01,overlap_volume=(module^lap).volume(),
                              root_contact_area=area(hull),module_contact_area=area(module),end_contacts=contact)

def certify(dz):
    from coupon_solid_window import cavity
    _,_,lap,report=pieces(dz)
    obs,eps=cavity(dz,160,.25);g=lap.min_gap(obs,1.)
    # The cavity was eroded by a cylinder containing the entire .06 sphere.
    # A g-neighbourhood of the lap lies inside that erosion; a (g+.06)
    # neighbourhood therefore lies inside the pre-erosion faceted cavity.
    report["true_exterior_lower"]=g+.06-eps
    assert report["true_exterior_lower"]>=.45,report
    return report
