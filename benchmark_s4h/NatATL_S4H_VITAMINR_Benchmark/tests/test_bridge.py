"""These tests require no third-party packages."""
from compare.format_bridge import parse_model,to_s4h


def fixture():
 return '\n'.join(['Transition',
   'IDLE|IDLE GO|IDLE,IDLE|GO,GO|GO',
   '0 IDLE|IDLE,GO|IDLE,IDLE|GO,GO|GO',
   'Name_State','s0 s1','Initial_State','s0',
   'Atomic_propositions','goal p1',
   'Labelling','0 1','1 1','Number_of_agents','2',''])


def test_s4h_bridge_keeps_joint_action_count():
 data=fixture()
 result=parse_model(data)
 assert len(result['transitions'])==8
 legacy,formula,metadata=to_s4h(data,operator='X',coalition=[1],bound=2)
 assert formula=='<{1},2>Xa'
 assert 'II' in legacy and 'AA' in legacy
 assert 'a b' in legacy
 assert metadata['exact_transition_preserving']
 assert not metadata['bound_equivalent_to_vitamin']


def test_cgs_rejects_non_total():
 source=fixture().replace('IDLE|IDLE GO|IDLE,IDLE|GO,GO|GO','IDLE|IDLE 0')
 try:parse_model(source)
 except ValueError as e: assert 'Incomplete' in str(e)
 else:raise AssertionError('Expected CGS incompleteness error')


def test_missing_idle_rejected():
 source=fixture().replace('IDLE|IDLE GO|IDLE,IDLE|GO,GO|GO','GO|IDLE GO|IDLE,IDLE|GO,GO|GO')
 try:parse_model(source)
 except ValueError as e: assert 'Nondeterministic' in str(e)
 else:raise AssertionError('Expected duplicate action error')
