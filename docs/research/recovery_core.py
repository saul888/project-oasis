"""Synthetic two-stage recovery benchmark. No real robot or external benchmark."""
from dataclasses import dataclass
from itertools import product
from random import Random
import json
import math
import unittest

@dataclass(frozen=True)
class Action:
    first: float
    failure: tuple[float, ...]  # unconditional probabilities of failure modes
    observation: tuple[int, ...]  # observed label for each mode
    rescue: tuple[tuple[float, ...], ...]  # mode x retry-action success

    def __post_init__(self):
        n = len(self.failure)
        if not n or len(self.observation) != n or len(self.rescue) != n:
            raise ValueError('inconsistent failure modes')
        if not math.isclose(self.first + sum(self.failure), 1.0, abs_tol=1e-9):
            raise ValueError('probabilities must sum to one')
        if not self.rescue[0] or any(len(row) != len(self.rescue[0]) for row in self.rescue):
            raise ValueError('inconsistent retry actions')
        if any(not 0 <= x <= 1 for x in (self.first, *self.failure, *(v for row in self.rescue for v in row))):
            raise ValueError('invalid probability')

    def recovery(self, observe=True):
        groups = set(self.observation) if observe else {0}
        labels = self.observation if observe else (0,) * len(self.failure)
        return sum(max(sum(p * self.rescue[i][a] for i,p in enumerate(self.failure) if labels[i] == g)
                       for a in range(len(self.rescue[0]))) for g in groups)

    def value(self, q, observe=True):
        if not 0 <= q <= 1:
            raise ValueError('invalid availability')
        return self.first + q * self.recovery(observe)

def choose(actions, q, observe=True):
    return max(range(len(actions)), key=lambda a: actions[a].value(q, observe))

def examples():
    # Same first-stage success rates, different recovery accessibility.
    a = Action(.75, (.25,), (0,), ((.2,),))
    b = Action(.50, (.50,), (0,), ((1.,),))
    blocked = Action(.50, (.50,), (0,), ((0.,),))
    return {'recoverable_failure': (a,b), 'blocked_failure': (a,blocked)}

def evaluate(seed=137, n=10000):
    rng = Random(seed)
    total = dict(myopic=0., recovery_aware=0., no_observation=0.)
    reversals = 0
    for _ in range(n):
        actions = []
        for _ in range(3):
            f = rng.random()
            weights = [rng.random() for _ in range(3)]
            failure = tuple((1-f)*w/sum(weights) for w in weights)
            rescue = tuple(tuple(rng.random() for _ in range(3)) for _ in range(3))
            observation = tuple(rng.randrange(2) for _ in range(3))
            actions.append(Action(f, failure, observation, rescue))
        q = rng.random()
        m = max(range(3), key=lambda i: actions[i].first)
        a = choose(actions,q)
        b = choose(actions,q,False)
        vm, va, vb = actions[m].value(q), actions[a].value(q), actions[b].value(q,False)
        assert va + 1e-12 >= max(vm,vb)
        reversals += va > vm + 1e-12
        for k,v in zip(total,(vm,va,vb)):
            total[k] += v
    return {'status':'synthetic_exact_expectations','seed':seed,'instances':n,
            'means_percent':{k:100*v/n for k,v in total.items()},
            'myopic_suboptimal_percent':100*reversals/n,
            'limitations':['random toy distribution','known model','oracle comparison','not external or physical validation']}

class Tests(unittest.TestCase):
    def test_reversal(self):
        a,b = examples()['recoverable_failure']
        self.assertEqual(choose((a,b),0),0)
        self.assertEqual(choose((a,b),1),1)
        self.assertAlmostEqual(a.value(5/9),b.value(5/9))
    def test_blocked(self):
        self.assertEqual(choose(examples()['blocked_failure'],1),0)
    def test_information(self):
        a = Action(.0,(.5,.5),(0,1),((1.,0.),(0.,1.)))
        self.assertEqual(a.recovery(),1.)
        self.assertEqual(a.recovery(False),.5)
    def test_invalid(self):
        with self.assertRaises(ValueError): Action(.9,(.5,),(0,),((1.,),))
    def test_grid(self):
        for actions,q in product(examples().values(),[i/100 for i in range(101)]):
            self.assertGreaterEqual(actions[choose(actions,q)].value(q)+1e-12, max(a.value(q) for a in actions))

if __name__ == '__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    print(json.dumps(evaluate(),indent=2))
