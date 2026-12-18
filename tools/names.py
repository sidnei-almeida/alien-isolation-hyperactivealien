import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import guid_names
def load(): return guid_names()
