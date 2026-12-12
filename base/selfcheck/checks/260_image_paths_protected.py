# --------------------------------------------------------------------------------
# Check: nothing under the image's directories is writable or mounted
# --------------------------------------------------------------------------------
# The image puts this file in $SBX_PREFIX/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

from image_roots import base_root_list
from protected_paths import protected_paths_result
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_image_paths_protected() -> CheckResult:
    return protected_paths_result(base_root_list(layout_from_environment()))


CHECK_LIST = [Check("image-paths-protected", _check_image_paths_protected)]
