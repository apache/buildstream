import os
from typing import List

import pytest

from buildstream._testing import cli_integration as cli  # pylint: disable=unused-import
from buildstream._testing.runcli import CliIntegration
from buildstream._testing._utils.site import HAVE_SANDBOX

pytestmark = pytest.mark.integration


DATA_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)), "shell-junctions")


# execute_shell()
#
# Helper to run `bst shell` against the junction test project, first ensuring
# that the target (and any --with elements) are built.
#
# Args:
#    cli (CliIntegration): The cli runner fixture
#    command (list): The command argv list
#    element (str): The primary element to shell into
#    other_elements (list(str)): Additional elements to stage via --with, using
#        junction-qualified names (e.g. "junction.bst:tool.bst")
#
def execute_shell(
    cli_integration: CliIntegration,
    command: List[str],
    *,
    element: str = "extra.bst",
    other_elements: List[str] | None = None,
):
    project = str(DATA_DIR)

    # Ensure the primary element and any --with elements are built. --with
    # elements are junction-qualified (e.g. "junction.bst:tool.bst"), and that
    # full name is also how they are built from the parent project.
    for target in [element] + (other_elements or []):
        result = cli_integration.run(project=project, args=["build", target])
        assert result.exit_code == 0, f"failed to build {target}"

    args = ["shell"]
    for other_element in other_elements or []:
        args += ["--with", other_element]
    args += [element, "--", *command]

    return cli_integration.run(project=project, args=args)


# A shell into the primary element (app.bst) has the junction's tool element in
# its runtime closure, so /bin/cat (provided by the junction's base) and the
# tool's files are available.
@pytest.mark.skipif(not HAVE_SANDBOX, reason="Only available with a functioning sandbox")
def test_shell_with_junction_dependency(cli_integration):
    result = execute_shell(cli_integration, ["/bin/cat", "tool.txt"], element="app.bst")
    assert result.exit_code == 0, "shell into app.bst should have the junction's files available"
    assert result.output == "tool file\n"


# A shell into a standalone element (extra.bst) that has no junction dependency
# must NOT have the junction's files available.
@pytest.mark.skipif(not HAVE_SANDBOX, reason="Only available with a functioning sandbox")
def test_shell_without_with_has_no_junction_files(cli_integration):
    result = execute_shell(cli_integration, ["/bin/cat", "tool.txt"], element="extra.bst")
    assert result.exit_code != 0, "extra.bst has no junction dependency, so /bin/cat should be unavailable"


# The core junction --with scenario: a standalone element (extra.bst) that has no
# junction dependency gains the junction's files when a junction element is
# requested with --with. This exercises staging of a --with element across a
# junction boundary, including that element's transitive dependencies.
@pytest.mark.skipif(not HAVE_SANDBOX, reason="Only available with a functioning sandbox")
def test_shell_with_junction_element(cli_integration):
    result = execute_shell(
        cli_integration,
        ["/bin/cat", "tool.txt"],
        element="extra.bst",
        other_elements=["junction.bst:tool.bst"],
    )
    assert (
        result.exit_code == 0
    ), "shelling extra.bst with --with junction.bst:tool.bst should make /bin/cat and tool.txt available"
    assert result.output == "tool file\n"


# A --with element that is already a transitive runtime dependency of the primary
# element (base.bst is in app.bst's closure via tool.bst) must not be staged
# twice, and the shell must still come up cleanly with the files available.
@pytest.mark.skipif(not HAVE_SANDBOX, reason="Only available with a functioning sandbox")
def test_shell_with_junction_element_transitive_dependency(cli_integration):
    result = execute_shell(
        cli_integration,
        ["/bin/cat", "tool.txt"],
        element="app.bst",
        other_elements=["junction.bst:base.bst"],
    )
    assert result.exit_code == 0, "a --with element already in the primary's closure should not be double-staged"
    assert result.output == "tool file\n"


# Two --with elements that share a runtime dependency (base.bst) must each have
# their artifact staged at most once. A double-stage of the shared dependency
# would surface as an overlap error.
@pytest.mark.skipif(not HAVE_SANDBOX, reason="Only available with a functioning sandbox")
def test_shell_with_junction_elements_shared_dependency(cli_integration):
    result = execute_shell(
        cli_integration,
        ["/bin/cat", "tool.txt"],
        element="extra.bst",
        other_elements=["junction.bst:tool.bst", "junction.bst:base.bst"],
    )
    assert (
        result.exit_code == 0
    ), "two --with junction elements sharing base.bst should be staged without overlap errors"
    assert result.output == "tool file\n"


# The --with element's own files must be available alongside the primary
# element's files, and the primary element's files must remain readable using a
# command provided by the --with element.
@pytest.mark.skipif(not HAVE_SANDBOX, reason="Only available with a functioning sandbox")
def test_shell_with_junction_element_reads_primary_file(cli_integration):
    result = execute_shell(
        cli_integration,
        ["/bin/cat", "extra.txt"],
        element="extra.bst",
        other_elements=["junction.bst:base.bst"],
    )
    assert result.exit_code == 0, "the --with element should provide /bin/cat to read the primary element's file"
    assert result.output == "extra file\n"
