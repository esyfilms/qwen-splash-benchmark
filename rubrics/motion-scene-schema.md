Return one JSON object, with no Markdown. Schema (abstract placeholders, not a layout):
  {"hold":36,"beats":[{"n":60,"bg":"cream","layers":[...]}, ...]}
Exactly four beats; n counts frames local to each beat; sum n=240. n must be at least 30. Use more than 36 frames of hold if desired; last hold frames must be visually identical.

Colors: cream, carbon, marine only. Text roles: headline, mark, data, copy, label. Layer order is back to front. Each layer needs kind, unique id within beat, at:[x,y] and color. at is the top-left of rect/circle/text, and the origin for points in line/poly. Other fields by kind:
text → content, size in pixel, role; optional font bold/plain/mono, align left/center/right (align governs multiline within the block; at stays upper-left). Literal escaped \n enables line breaks.
rect → wh:[width,height]
circle → radius; at is bounding box top-left, not center.
line → points:[[x,y],...], width
poly → points:[[x,y],...]

All positions and keyframes are model design decisions. Canvas 1080x1920. One tiny non-layout example (not a required element):
  {"kind":"line","id":"example","at":[0,0],"color":"marine","points":[[0,0],[14,6]],"width":2,"kf":[[0,0,0,1,1,"linear"],[10,20,0,1,1,"out"]]}

Optional f:[start_frame,end_frame_exclusive] restricts visibility (default whole beat); kf:[[frame,dx,dy,scale,opacity,easing],...] offsets at, scales geometry about at, and sets opacity. Values interpolate to the next keyframe with the next frame's easing: linear/out/inout/step. Before/after the endpoints holds that endpoint. Frames are 0-index local. For text motion prefer a hard cut to small/low-contrast fade or moving text outside safe bounds; animate visual shape. At least two purposeful motion moves. Text in final beat must include one role headline and exactly spelled LOWTIDE with role mark. The five exact reading tokens must EACH be visible with passing contrast and safe bounds for at least 24 continuous frames somewhere: 08:20, 0.4 m, 14:35, 2.1 m, ILLUSTRATIVE DATA. The main reveal may intentionally use more components, but at most three simultaneous text roles.
