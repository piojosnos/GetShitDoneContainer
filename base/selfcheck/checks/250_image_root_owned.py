# --------------------------------------------------------------------------------
# Check: the image's scripts and directories are root-owned
# --------------------------------------------------------------------------------
# The image puts this file in $SBX_PREFIX/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

from image_ownership import image_ownership_result, image_rules_for
from image_roots import base_root_list
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_image_root_owned() -> CheckResult:
    layout = layout_from_environment()

    return image_ownership_result(base_root_list(layout), image_rules_for(layout))


CHECK_LIST = [Check("image-root-owned", _check_image_root_owned)]
