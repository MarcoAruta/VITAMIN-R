#!/usr/bin/env python3
"""Static NatATL generated-CGS sanity checks; independent of VITAMIN parser deps."""
from __future__ import annotations
import itertools
from generate_cases import generate


def validate(states:int,agents:int,props:int):
    for family in ('easy_positive','history_alias','label_patterns'):
        model,meta=generate(family,states=states,agents=agents,props=props,seed=0)
        lines=model.splitlines()
        assert lines[0]=='Transition'
        boundary=lines.index('Name_State')
        rows=lines[1:boundary]
        assert len(rows)==states,(family,len(rows),states)
        expected={'|'.join(t) for t in itertools.product(('IDLE','GO'),repeat=agents)}
        for row in rows:
            cells=row.split(' ')
            assert len(cells)==states,(family,'width',len(cells))
            labels=[action for cell in cells if cell!='0' for action in cell.split(',')]
            assert len(labels)==2**agents,(family,'actions count',len(labels))
            assert len(set(labels))==len(labels),(family,'duplicate joint action')
            assert set(labels)==expected,(family,'missing profile')
        assert len(meta['action_alphabet'])==2
    print(f'CGS rectangular/total check passed: {states} states, {agents} agents, {props} AP')


if __name__=='__main__':
    validate(50,2,8)
    validate(100,8,12)
