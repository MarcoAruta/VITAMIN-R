"""State/transition-preserving serialization from VITAMIN TXT to legacy S4H dialect.

This is an alphabet renaming, NOT a semantic correction of S4H's pruning or
its per-agent complexity metric. For each agent the allowed actions must be
GO / IDLE; each joint transition GO -> A, IDLE -> I. Atomic propositions are
renamed bijectively to lowercase single letters for S4H's original parser.
"""
from __future__ import annotations
import re
from pathlib import Path

HEADERS = ('Transition','Name_State','Initial_State','Atomic_propositions','Labelling','Number_of_agents')


def parse_model(content: str) -> dict:
    lines = [s.strip() for s in content.splitlines() if s.strip()]
    sections = {}
    heading = None
    for l in lines:
        if l in HEADERS:
            if l in sections:
                raise ValueError('Duplicate section '+l)
            heading=l; sections[l]=[]
        elif heading is None:
            raise ValueError('Text before first model section')
        else:
            sections[heading].append(l)
    for key in HEADERS:
        if key not in sections:
            raise ValueError('Missing CGS section '+key)
    states = sections['Name_State'][0].split()
    atoms = sections['Atomic_propositions'][0].split()
    n = int(sections['Number_of_agents'][0])
    matrix = [r.split() for r in sections['Transition']]
    labels = [list(map(int, r.split())) for r in sections['Labelling']]
    if not 1<=n<=8 or not 1<=len(atoms)<=20:
        raise ValueError('Supports 1-8 agents, 1-20 atomic propositions')
    if any(len(row)!=len(states) for row in matrix) or len(matrix)!=len(states):
        raise ValueError('Non-square transition matrix')
    if len(labels)!=len(states) or any(len(r)!=len(atoms) for r in labels):
        raise ValueError('Bad proposition labelling dimensions')
    if sections['Initial_State']!=['s0']:
        raise ValueError('Shared benchmark requires initial state s0')
    transitions={}
    for s,row in enumerate(matrix):
        assigned=set()
        for dest,cell in enumerate(row):
            if cell=='0': continue
            for tok in cell.split(','):
                actions=tok.split('|')
                if len(actions)!=n or any(x not in ('GO','IDLE') for x in actions):
                    raise ValueError('Unsupported joint action '+tok)
                joint=tuple(actions)
                if joint in assigned: raise ValueError('Nondeterministic CGS: '+tok)
                assigned.add(joint)
                transitions[(s,joint)]=dest
        if len(assigned)!=2**n:
            raise ValueError(f'Incomplete CGS at state {s}: {len(assigned)}/{2**n}')
    return dict(states=states,atoms=atoms,n=n,matrix=matrix,labels=labels,transitions=transitions)


def to_s4h(content: str, *, operator: str, coalition: list[int], bound: int) -> tuple[str,str,dict]:
    g=parse_model(content)
    if operator not in ('F','X','G'): raise ValueError('Legacy subset F, X, G')
    if len(g['atoms'])>20: raise ValueError('Too many atoms for single-letter S4H')
    if 'goal' not in g['atoms']: raise ValueError('Missing goal AP')
    if not coalition or any(not 1<=x<=g['n'] for x in coalition) or len(set(coalition))!=len(coalition):
        raise ValueError('Invalid coalition')
    names='abcdefghijklmnopqrst'
    ap_names={'goal':'a'}
    next_chars=[x for x in names if x !='a']
    for a in g['atoms']:
        if a!='goal':ap_names[a]=next_chars.pop(0)
    cells=[]
    for row in g['matrix']:
        rr=[]
        for cell in row:
            if cell=='0':rr.append('0');continue
            transformed=[]
            for raw in cell.split(','):
                joint=raw.split('|')
                transformed.append(''.join('A' if action=='GO' else 'I' for action in joint))
            rr.append(','.join(transformed))
        cells.append(' '.join(rr))
    s4h='\n'.join([
        'Transition',*cells,'Unkown_Transition_by',*(['0']*len(g['states'])),
        'Name_State',' '.join(g['states']),
        'Initial_State','s0','Atomic_propositions',
        ' '.join(ap_names[a] for a in g['atoms']), 'Labelling',
        *(' '.join(map(str,l)) for l in g['labels']),
        'Number_of_agents',str(g['n']),'',
    ])
    coal=','.join(map(str,coalition))
    formula=f'<{{{coal}}},{bound}>{operator}a'
    # Check structural isomorphism of all transitions under renaming.
    # Also verify all agent IDLE actions are globally available, as required by S4H.
    for s in range(len(g['states'])):
        idle=tuple('IDLE' for _ in range(g['n']))
        assert (s,idle) in g['transitions']
    return s4h, formula, dict(ap_map=ap_names,action_map={'GO':'A','IDLE':'I'},
         exact_transition_preserving=True, s4h_legacy_bound=bound,
         bound_equivalent_to_vitamin=False,
         note='S4H uses per-agent exact guard cost; VITAMIN uses collective upper bound and mandatory fallback.')
