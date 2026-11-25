"""Minimal /usr/bin/time -v substitute: runs cmd, prints peak RSS of child to stderr."""
import resource, subprocess, sys
p = subprocess.run(sys.argv[1:])
sys.stderr.write(f"\nMaximum resident set size (kbytes): {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}\n")
sys.exit(p.returncode)
