import matplotlib.pyplot as plt
import numpy as np
import scipy.optimize as opt

#Basically, we want to find the optimal strategy for a baseball player with hit rate p
#We assume that the batter and the pitcher decide to decides to swing/wait and the pitcher decides to throw a strike/ball before the pitch
#Walks worth 1, home runs worth 4, strikes worth 0
#Then we wish to compute and maximize the probability of reaching the "climactic state" of 2 strikes and 3 balls by adjusting the hit rate p
class state:
    def __init__(self,a=0,e=0, q=0):
        self.e=e
        self.a=a
        self.q=q
    
class play(state):
    def __init__(self, strike, ball, p=0.5):
        self.strike=strike
        self.ball=ball
        #We algebraically compute the expected value as a function of a as below, then apply the indifference principal
        #We differentiate WRT a, set it equal to 0 so our opponent can't use our strategy against us, and solve for a, which yeilds the expression below
        self.a=(self.ball.e - self.strike.e)/(4*p + (1-p)*self.strike.e - 2*self.strike.e + self.ball.e)
        #We use symmetry to compute the expected number of points of the pitch based on the probability that the batter swings and the pitcher pitches a strike
        #By symmetry of the expected value table, the probability that the batter swings is equal to the probability that the pitcher pitches a strike
        #Call them both a, and we compute the expected value based on the expected values of the states we move into when we gain a strike/ball or hit a home run
        self.e=self.a*self.a*p*4 + self.a*self.a*(1-p)*self.strike.e + 2*self.a*(1-self.a)*self.strike.e + (1-self.a)*(1-self.a)*self.ball.e
        #q here is the probability of reaching the "climactic state" of 2 strikes and 3 balls
        #Again, we compute q based on the probabilities of moving to new states and their probabilities of reaching the "climactic state"
        self.q=self.a*self.a*(1-p)*self.strike.q+2*self.a*(1-self.a)*self.strike.q+(1-self.a)*(1-self.a)*self.ball.q

Walk=state(1,1)
Walk.e=1
StrikeOut=state(0,0)
StrikeOut.e=0
HomeRun=state(4,4)
HomeRun.e=4

#Computes probability of reaching the climatic state from the initial state of 0 strikes and 0 balls as a function of the hit rate p
def function(x):
    p=x
    #We work backwards from the climactic state
    One=play(StrikeOut, Walk, p)
    One.q=1
    #1 strike, 3 balls
    Two=play(One, Walk, p)
    #0 strikes, 3 balls
    Three=play(Two, Walk, p)

    #2 strikes, 2 balls
    Four=play(StrikeOut, One, p)
    #1 strike, 2 balls
    Five=play(Four, Two, p)
    #0 strikes, 2 balls
    Six=play(Five, Three, p)

    #2 strikes, 1 ball
    Seven=play(StrikeOut, Four, p)
    #1 strike, 1 ball
    Eight=play(Seven, Five, p)
    #0 strikes, 1 ball
    Nine=play(Eight, Six, p)

    #2 strikes, 0 balls
    Ten=play(StrikeOut, Seven, p)
    #1 strike, 0 balls
    Eleven=play(Ten, Eight, p)
    #0 strikes, 0 balls. This is our starting state
    Twelve=play(Eleven, Nine, p)
    q=Twelve.q
    #Technically don't need these variables, but it's cool to see the expected value of the game as a function of p
    a=Twelve.a
    e=Twelve.e
    #saving some memory here
    del One, Two, Three, Four, Five, Six, Seven, Eight, Nine, Ten, Eleven, Twelve
    return q

#The optimize package has only a minimizing feature
def neg_function(x):
    return -function(x)

#There's a singularity at p=0
x=np.linspace(.001,1,999)
y=function(x)
plt.plot(x,y)
plt.show()

#Had to put the bounds in, otherwise it gives an answer at x=5, which makes no sense for the problem
#As an aside, we're maximizing over the interval [0.1,1] since the maximization can include endpoints. I get that [(0.1,1)] is required for python notation, but it really looks like an open interval (0.1,1)
min = opt.minimize(neg_function,x0=0.3, bounds=[(.01,1)])
print(min)

#Naive maximization. Not as precise
print(np.max(y))