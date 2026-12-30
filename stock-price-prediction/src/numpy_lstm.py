"""Small genuine LSTM with backpropagation through time and Adam.
Used as a reproducible offline fallback when TensorFlow isn't installed.
"""
import numpy as np

class NumpyLSTM:
    def __init__(self, inputs, units=12, seed=42):
        self.h=units
        rng=np.random.default_rng(seed)
        self.p={"W":rng.normal(0, 1/np.sqrt(inputs+units),(inputs+units,4*units)),
                "b":np.zeros(4*units),"V":rng.normal(0,.15,(units,1)),"c":np.zeros(1)}
        self.p["b"][units:2*units]=1
    @staticmethod
    def sigmoid(z): return 1/(1+np.exp(-np.clip(z,-40,40)))
    def forward(self,X,cache=False):
        n,t,_=X.shape; h=np.zeros((n,self.h)); cell=h.copy(); states=[]
        for i in range(t):
            joined=np.concatenate([X[:,i,:],h],axis=1)
            g=joined@self.p["W"]+self.p["b"]
            a,b,c,d=np.split(g,4,axis=1)
            i_gate,f_gate,o_gate=self.sigmoid(a),self.sigmoid(b),self.sigmoid(d)
            candidate=np.tanh(c); old=cell
            cell=f_gate*old+i_gate*candidate; h=o_gate*np.tanh(cell)
            if cache: states.append((joined,old,cell,i_gate,f_gate,candidate,o_gate))
        result=(h@self.p["V"]+self.p["c"]).ravel()
        return (result,h,states) if cache else result
    def predict(self,X): return self.forward(X)
    def gradients(self,X,y):
        pred,h,states=self.forward(X,True)
        g={k:np.zeros_like(v) for k,v in self.p.items()}
        delta=(2*(pred-y)/len(y))[:,None]
        g["V"]=h.T@delta; g["c"]=delta.sum(0)
        dh=delta@self.p["V"].T; dc=np.zeros_like(dh)
        for joined,old,cell,i,f,c,o in reversed(states):
            tanh_cell=np.tanh(cell)
            do=dh*tanh_cell; dc=dc+dh*o*(1-tanh_cell**2)
            di=dc*c; df=dc*old; dg=dc*i
            dz=np.concatenate([di*i*(1-i),df*f*(1-f),dg*(1-c*c),do*o*(1-o)],axis=1)
            g["W"]+=joined.T@dz; g["b"]+=dz.sum(0)
            dh=(dz@self.p["W"].T)[:,-self.h:]; dc=dc*f
        return g
    def fit(self,X,y,Xv,yv,epochs=160):
        m={k:np.zeros_like(v) for k,v in self.p.items()}; v={k:a.copy() for k,a in m.items()}
        best=float("inf"); bestp=None; patience=0; step=0
        for ep in range(epochs):
            for start in range(0,len(X),16):
                grad=self.gradients(X[start:start+16],y[start:start+16]); step+=1
                for k in self.p:
                    a=np.clip(grad[k],-5,5); m[k]=.9*m[k]+.1*a; v[k]=.999*v[k]+.001*a*a
                    self.p[k]-=.003*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
            loss=np.mean((self.predict(Xv)-yv)**2)
            if loss<best-1e-7:
                best=loss; bestp={k:a.copy() for k,a in self.p.items()}; patience=0
            else:
                patience+=1
                if patience>=15: break
        self.p=bestp
        return ep+1
