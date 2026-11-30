"""Merge slides/NN_*/slide.pptx (one slide each, same template) into one deck, in folder order."""
import copy, io, os, sys
from pptx import Presentation
from pptx.oxml.ns import qn

SL = sys.argv[1]; OUT = sys.argv[2]
folders = sorted(d for d in os.listdir(SL) if d[:2].isdigit() and os.path.exists(os.path.join(SL, d, 'slide.pptx')))
deck = Presentation(os.path.join(SL, folders[0], 'slide.pptx'))
layouts = {l.name: l for l in deck.slide_layouts}
RID = qn('r:embed'), qn('r:link'), qn('r:id')
for d in folders[1:]:
    src = Presentation(os.path.join(SL, d, 'slide.pptx')).slides[0]
    new = deck.slides.add_slide(layouts.get(src.slide_layout.name, deck.slide_layouts[0]))
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    bg = src._element.cSld.find(qn('p:bg'))
    if bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(bg))
    for sh in src.shapes:
        el = copy.deepcopy(sh._element)
        for node in el.iter():
            for a in RID:
                rid = node.get(a)
                if rid and rid in src.part.rels:
                    rel = src.part.rels[rid]
                    if 'image' in rel.reltype:
                        _, new_rid = new.part.get_or_add_image_part(io.BytesIO(rel.target_part.blob))
                        node.set(a, new_rid)
                    elif rel.is_external:
                        node.set(a, new.part.relate_to(rel.target_ref, rel.reltype, is_external=True))
        new.shapes._spTree.append(el)
deck.save(OUT)
print(len(deck.slides), 'slides ->', OUT)
