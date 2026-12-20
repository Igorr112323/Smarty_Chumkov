"""Small CPU diagnostic for precision comparisons."""
import os
from tools.extract38 import enable_runtime
from tools.polarity38 import evaluate
from spanver.floating38 import Engine

def diagnose(raw,tag):
    h=enable_runtime()
    net=Engine(os.environ['SPANVER_NLI_HOME'],raw,3)
    evaluate(net,tag)
