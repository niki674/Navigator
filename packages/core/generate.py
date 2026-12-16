"""Build the corridor graph from manually marked SVG coordinates."""
from pathlib import Path

import math
from packages.core.routing import connect

MAPS = Path(__file__).resolve().parents[2] / "maps"
# Left/right corridor axes, top cross passage, bottom landings, top stair access.
# Each door is (x,y) in the original SVG viewBox, numbered in list order.
FLOORS = {
    1: (130,605,91,464,57,[
        (118,123),(117,201),(117,261),(140,306),(140,341),(140,394),
        (594,169),(594,201),(594,270),(618,211),(618,339),(618,416),
        (117,181),(117,398),(141,178),(141,221),(141,264),
        (140,373),(140,417),(140,440),
        (617,152),(174,104),(204,105),(506,103),
        (254,120),(278,120),(358,120),(383,120),(407,120),(432,120),
        (456,120),(479,118)]),
    2: (129,605,64,459,32,[
        (116,138),(116,181),(116,227),(116,250),(116,274),(116,298),
        (116,344),(116,390),(593,180),(593,202),(593,251),(593,273),
        (617,319),(617,368),(617,438),(203,76),(302,76),(410,76),(530,76),
        (116,321),(116,367),(116,413),(116,437),(141,181),(141,204),
        (141,227),(141,273),(140,345),(139,402),(139,425),
        (593,368),(593,389),(617,181),(617,204),
        (617,251),(617,273),
        (174,76),(437,76),(508,76),(278,53),(304,53),(351,53),
        (435,53),(460,53),(508,53)]),
    3: (125,604,59,443,32,[
        (113,172),(113,227),(137,228),(137,295),(137,420),
        (592,183),(592,216),(616,181),(616,286),(592,349),
        (201,70),(327,70),(408,70),(530,70),
        (113,262),(113,357),(137,171),
        (616,139),(269,70),(302,70),(149,70),
        (220,47),(328,47),(376,47),(481,47)]),
    4: (91,654,114,None,51,[
        (103,171),(103,235),(103,285),(643,233),(643,290),
        (150,133),(180,133),(210,133),(326,133),(356,133),
        (387,133),(418,133),(534,133),(564,133),(594,133),
        (79,261),(79,330),(626,133),
        (210,96),(357,96),(388,96),(418,96),(534,96)])
}


def build():
    nodes, edges, ids, stairs = [], {}, {}, {}

    def node(x, y, label=''):
        key = (floor, x, y)
        if key not in ids:
            ids[key] = len(nodes)
            nodes.append([floor, x, y, label])
        elif label:
            nodes[ids[key]][3] = label
        return ids[key]

    def link(a, b):
        connect(edges, a, b, math.dist(nodes[a][1:3], nodes[b][1:3]))

    for floor, (left,right,top,bottom,landing,doors) in FLOORS.items():
        axes = {left: [top], right: [top]}
        horizontal = [left,right]
        lower_passage = [231,480]
        for number, (x,y) in enumerate(doors,1):
            door = node(x,y,str(floor*100+number))
            side = min(axes,key=lambda v:abs(v-x))
            if floor==1 and 231<x<480:
                lower_passage.append(x)
                link(door,node(x,107))
            elif abs(side-x) <= 16:
                axes[side].append(y)
                link(door,node(side,y))
            else:
                horizontal.append(x)
                link(door,node(x,top))

        for side,upper,lower,x,foot in [
            (left,'А','В', [0,162,162,159,144][floor],106),
            (right,'Б','Г',[0,575,573,571,614][floor],652 if floor==3 else 619)]:
            # The fourth floor has no end-of-wing stairs.
            for code,sx,sy in [(upper,x,landing),(lower,foot,bottom)]:
                if sy is None:
                    continue
                bends = {(1,"Б"): [(605,87),(582,87),(582,57)],
                         (3,"Г"): [(604,368),(656,368),(656,443)],
                         (4,"А"): [(91,114),(117,114),(117,51)],
                         (4,"Б"): [(654,114),(625,114),(625,51)]}.get((floor,code),[(side,sy)])
                axes[side].append(bends[0][1])
                stair = node(sx,sy,code)
                chain = [node(*xy) for xy in bends] + [stair]
                for a,b in zip(chain,chain[1:]):
                    link(a,b)
                if (floor-1,code) in stairs:
                    connect(edges,stair,stairs[floor-1,code],95)
                stairs[floor,code] = stair
        for x,ys in axes.items():
            ordered = sorted(set(ys))
            for a,b in zip(ordered,ordered[1:]):
                link(node(x,a),node(x,b))
        if floor == 1:
            upper = [(left,91),(231,91),(231,68),(480,68),(480,91),(right,91)]
            lower = [(231,91)] + [(x,107) for x in sorted(lower_passage)] + [(480,91)]
            for a,b in zip(lower,lower[1:]):
                link(node(*a),node(*b))
            cross = ([(x,91) for x in sorted(horizontal) if x<231] + upper[1:-1]
                     + [(x,91) for x in sorted(horizontal) if x>480])
        else:
            cross = [(x,top) for x in sorted(horizontal)]
        for a,b in zip(cross,cross[1:]):
            link(node(*a),node(*b))
    return nodes,edges
