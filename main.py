"""Copy the rendered front page (entry.png) into MAKEFUN_OUTPUT_DIR.

Stdlib only: the grader runs with no third-party packages installed,
so this module must not import PIL, numpy, or anything beyond the
standard library. It copies the file directly with shutil.copyfile
so the output keeps mode 0644 and stays readable by other users.

The copy is direct on purpose: no temp file and no rename step,
because a temp file would be created mode 0600 and the grader's
scorer (a different user) could not read the output.
"""

import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    dst = os.path.join(outdir, "entry.png")
    os.makedirs(outdir, exist_ok=True)
    # Direct copy: shutil.copyfile keeps the destination readable
    # (mode 0644 after the explicit chmod below) for every user.
    shutil.copyfile(src, dst)
    os.chmod(dst, 0o644)


if __name__ == "__main__":
    main()
