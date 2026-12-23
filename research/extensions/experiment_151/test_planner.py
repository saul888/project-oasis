import unittest,random,math
from planner import *
class Tests(unittest.TestCase):
    def test_joint_world_reference(self):
        for seed in range(24):
            m=generate(100+seed,size=2,blockers=1+seed%2,hazard=(0.,.12)[seed%2],noise=(0.,.15)[(seed//2)%2],slack=1)
            self.assertAlmostEqual(solve(m,"exact")["success"],brute(m),places=9,msg=str(m))
    def test_known_edge(self):
        m=Map(2,((0,1),),((0,1),),(.2,),0,1,1,0.)
        self.assertAlmostEqual(solve(m,"exact")["success"],.2)
        m=Map(2,((0,1),),((0,1),),(.2,),0,1,2,.1)
        self.assertAlmostEqual(solve(m,"exact")["success"],.2+.8*.1)
    def test_terminal_macro(self):
        m=Map(3,((0,1),(0,2),(1,2)),((0,1),(0,2)),(.3,.6),0,2,3,.12)
        model=Model(m); b=m.priors; path=(0,2)
        # A single direct move followed by best remaining 2-step route.
        q=.6; posterior=model.advance((.3,0.))
        expected=q+(1-q)*max(model.path_prob(x,posterior,False) for x in model.paths(0,2))
        self.assertAlmostEqual(model.route_score(path,b,3,False),expected)
    def test_probability_and_dominance(self):
        for seed in range(20):
            m=generate(250+seed,hazard=.12 if seed%2 else 0.,noise=.15 if seed%3==0 else 0.)
            ex=solve(m,'exact')['success']
            for meth in METHODS[1:]:
                v=solve(m,meth)['success']
                self.assertGreaterEqual(v,-1e-10); self.assertLessEqual(v,ex+1e-9)
    def test_actions_normalized(self):
        m=generate(123,hazard=.12,noise=.15); model=Model(m)
        for p in range(m.n):
            for a in model.actions(p):
                tr=model.transitions(p,m.priors,a)
                self.assertAlmostEqual(sum(w for w,*_ in tr),1)
                self.assertTrue(all(0<=b<=1 for _,_,post in tr for b in post))
if __name__=='__main__': unittest.main()
