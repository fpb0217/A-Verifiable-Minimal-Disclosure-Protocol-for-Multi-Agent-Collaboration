# Makes the circom/Groth16 backend importable from eval/: --zkp zkp_groth16:Groth16Backend
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "circom_groth16"))
from importlib import util as _u
_s = _u.spec_from_file_location("_groth16_impl", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "circom_groth16", "zkp_groth16.py"))
_m = _u.module_from_spec(_s); _s.loader.exec_module(_m)
Groth16Backend, PlonkBackend = _m.Groth16Backend, _m.PlonkBackend
