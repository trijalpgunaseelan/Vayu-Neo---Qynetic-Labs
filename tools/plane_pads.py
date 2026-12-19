#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""List SMD pads on nets that own a zone (GND planes, In4 power islands) that reach no via or through-hole pad
through tracks, so have no path to their plane. Run in the KiCad 9 chroot:
python3 tools/plane_pads.py board.kicad_pcb out.json"""
import pcbnew,collections,sys
b=pcbnew.LoadBoard(sys.argv[1]); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.BuildConnectivity(); cn=b.GetConnectivity()
zn={z.GetNetCode() for z in b.Zones()}
bad=collections.Counter(); ex=collections.defaultdict(list)
for p in b.GetPads():
    c=p.GetNetCode()
    if c<=0 or c not in zn or not p.GetNumber(): continue
    if p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH: continue
    seen={p.m_Uuid.AsString()}; st=[p]; ok=False
    while st and not ok:
        it=st.pop()
        for q in list(cn.GetConnectedTracks(it))+list(cn.GetConnectedPads(it)):
            u=q.m_Uuid.AsString()
            if u in seen: continue
            seen.add(u)
            if q.GetClass()=='PCB_VIA' or (q.GetClass()=='PAD' and q.GetAttribute()==pcbnew.PAD_ATTRIB_PTH): ok=True; break
            st.append(q)
    if not ok:
        n=p.GetNetname(); bad[n]+=1; ex[n].append(p.GetParentFootprint().GetReference()+'.'+p.GetNumber())
import json; json.dump({"board":sys.argv[1],"smd_pads_on_plane_nets_without_via_path":sum(bad.values()),"per_net":{n:{"count":k,"pads":ex[n]} for n,k in bad.most_common()}},open(sys.argv[2],"w"),indent=1)
print(f"{'passed' if not bad else 'failed'}  planes  {sum(bad.values())} SMD pads on plane nets with no via path, {len(bad)} nets")
for n,k in bad.most_common(20): print(f'info  planes  {n}: {k}, e.g. {" ".join(ex[n][:4])}')
