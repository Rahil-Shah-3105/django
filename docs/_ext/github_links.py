import ast
import functools
import importlib.util
import pathlib
from sphinx.util import logging
logger = logging.getLogger(__name__)


class CodeLocator(ast.NodeVisitor):
    def __init__(self):
        super().__init__()
        logger.debug(">>> Entering __init__()")
        self.current_path = []
        logger.debug("__init__(self=%s): self.current_path → %s", self, self.current_path)
        self.node_line_numbers = {}
        logger.debug("__init__(self=%s): self.node_line_numbers → %s", self, self.node_line_numbers)
        logger.debug("<<< Exiting __init__()")
        self.import_locations = {}
        logger.debug("__init__(self=%s): self.import_locations → %s", self, self.import_locations)

    @classmethod
    def from_code(cls, code):
        logger.debug(">>> Entering from_code(code=%s)", code)
        tree = ast.parse(code)
        logger.debug("from_code(code=%s): tree → %s", code, tree)
        logger.debug("from_code(cls=%s,code=%s): tree → %s", cls, code, tree)
        locator = cls()
        logger.debug("from_code(code=%s): locator → %s", code, locator)
        logger.debug("from_code(cls=%s,code=%s): locator → %s", cls, code, locator)
        locator.visit(tree)
        logger.debug("<<< Exiting from_code(code=%s)", code)
        return locator

    def visit_node(self, node):
        logger.debug(">>> Entering visit_node(node=%s)", node)
        self.current_path.append(node.name)
        self.node_line_numbers[".".join(self.current_path)] = node.lineno
        self.generic_visit(node)
        self.current_path.pop()
        logger.debug("<<< Exiting visit_node(node=%s)", node)

    def visit_FunctionDef(self, node):
        logger.debug(">>> Entering visit_FunctionDef(node=%s)", node)
        self.visit_node(node)
        logger.debug("<<< Exiting visit_FunctionDef(node=%s)", node)

    def visit_ClassDef(self, node):
        logger.debug(">>> Entering visit_ClassDef(node=%s)", node)
        self.visit_node(node)
        logger.debug("<<< Exiting visit_ClassDef(node=%s)", node)

    def visit_ImportFrom(self, node):
        logger.debug(">>> Entering visit_ImportFrom(node=%s)", node)
        for alias in node.names:
            if alias.asname:
                # Exclude linking aliases (`import x as y`) to avoid confusion
                # when clicking a source link to a differently named entity.
                logger.debug("visit_ImportFrom(node=%s): locator → %s", node, locator)
                logger.debug("visit_ImportFrom(node=%s): file_contents → %s", node, file_contents)
                logger.debug("visit_ImportFrom(node=%s): file → %s", node, file)
                logger.debug("visit_ImportFrom(self=%s,node=%s): file → %s", self, node, file)
                logger.debug("visit_ImportFrom(self=%s,node=%s): file_contents → %s", self, node, file_contents)
                logger.debug("visit_ImportFrom(self=%s,node=%s): locator → %s", self, node, locator)
                continue
            if alias.name == "*":
                # Resolve wildcard imports.
                file = module_name_to_file_path(node.module)
                file_contents = file.read_text(encoding="utf-8")
                locator = CodeLocator.from_code(file_contents)
                self.import_locations.update(locator.import_locations)
                self.import_locations.update(
                    {n: node.module for n in locator.node_line_numbers if "." not in n}
                )
            else:
                self.import_locations[alias.name] = ("." * node.level) + (
                    node.module or ""
                )
                logger.debug("<<< Exiting visit_ImportFrom(node=%s)", node)


@functools.lru_cache(maxsize=1024)
def get_locator(file):
    logger.debug(">>> Entering get_locator(file=%s)", file)
    file_contents = file.read_text(encoding="utf-8")
    logger.debug("get_locator(file=%s): file_contents → %s", file, file_contents)
    logger.debug("<<< Exiting get_locator(file=%s)", file)
    return CodeLocator.from_code(file_contents)


class CodeNotFound(Exception):
    pass


def module_name_to_file_path(module_name):
    logger.debug(">>> Entering module_name_to_file_path(module_name=%s)", module_name)
    # Avoid importlib machinery as locating a module involves importing its
    # parent, which would trigger import side effects.

    for suffix in [".py", "/__init__.py"]:
        file_path = pathlib.Path(__file__).parents[2] / (
            module_name.replace(".", "/") + suffix
        )
        if file_path.exists():
            logger.debug("<<< Exiting module_name_to_file_path(module_name=%s)", module_name)
            return file_path

    raise CodeNotFound


def get_path_and_line(module, fullname):
    logger.debug(">>> Entering get_path_and_line(module=%s,fullname=%s)", module, fullname)
    path = module_name_to_file_path(module_name=module)
    logger.debug("get_path_and_line(module=%s,fullname=%s): path → %s", module, fullname, path)

    locator = get_locator(path)
    logger.debug("get_path_and_line(module=%s,fullname=%s): locator → %s", module, fullname, locator)

    lineno = locator.node_line_numbers.get(fullname)
    logger.debug("get_path_and_line(module=%s,fullname=%s): lineno → %s", module, fullname, lineno)

    if lineno is not None:
        return path, lineno

    imported_object = fullname.split(".", maxsplit=1)[0]
    logger.debug("get_path_and_line(module=%s,fullname=%s): imported_object → %s", module, fullname, imported_object)
    try:
        imported_path = locator.import_locations[imported_object]
        logger.debug("get_path_and_line(module=%s,fullname=%s): imported_path → %s", module, fullname, imported_path)
    except KeyError:
        logger.error("Exception in get_path_and_line(module=%s,fullname=%s): %s", module, fullname, str(error), exc_info=True)
        raise CodeNotFound

    # From a statement such as:
    # from . import y.z
    # - either y.z might be an object in the parent module
    # - or y might be a module, and z be an object in y
    # also:
    # - either the current file is x/__init__.py, and z would be in x.y
    # - or the current file is x/a.py, and z would be in x.a.y
    if path.name != "__init__.py":
        # Look in parent module
        module = module.rsplit(".", maxsplit=1)[0]
        logger.debug("get_path_and_line(module=%s,fullname=%s): name → %s", module, fullname, name)
        logger.debug("get_path_and_line(module=%s,fullname=%s): imported_module → %s", module, fullname, imported_module)
    try:
        imported_module = importlib.util.resolve_name(
            name=imported_path, package=module
        )
    except ImportError as error:
        raise ImportError(
            f"Could not import '{imported_path}' in '{module}'."
        ) from error
    try:
        return get_path_and_line(module=imported_module, fullname=fullname)
    except CodeNotFound:
        if "." not in fullname:
            raise

        first_element, remainder = fullname.rsplit(".", maxsplit=1)
        # Retrying, assuming the first element of the fullname is a module.
        logger.debug("<<< Exiting get_path_and_line(module=%s,fullname=%s)", module, fullname)
        return get_path_and_line(
            module=f"{imported_module}.{first_element}", fullname=remainder
        )


def get_branch(version, next_version):
    logger.debug(">>> Entering get_branch(version=%s,next_version=%s)", version, next_version)
    if version == next_version:
        return "main"
    else:
        logger.debug("<<< Exiting get_branch(version=%s,next_version=%s)", version, next_version)
        return f"stable/{version}.x"


def github_linkcode_resolve(domain, info, *, version, next_version):
    logger.debug(">>> Entering github_linkcode_resolve(domain=%s,info=%s,version=%s,next_version=%s)", domain, info, version, next_version)
    if domain != "py":
        return None

    if not (module := info["module"]):
        return None

    try:
        path, lineno = get_path_and_line(module=module, fullname=info["fullname"])
    except CodeNotFound:
        logger.error("Exception in github_linkcode_resolve(domain=%s,info=%s,version=%s,next_version=%s)", domain, info, version, next_version, exc_info=True)
        return None

    branch = get_branch(version=version, next_version=next_version)
    logger.debug("github_linkcode_resolve(domain=%s,info=%s,version=%s,next_version=%s): branch → %s", domain, info, version, next_version, branch)
    relative_path = path.relative_to(pathlib.Path(__file__).parents[2])
    logger.debug("github_linkcode_resolve(domain=%s,info=%s,version=%s,next_version=%s): relative_path → %s", domain, info, version, next_version, relative_path)
    # Use "/" explicitly to join the path parts since str(file), on Windows,
    # uses the Windows path separator which is incorrect for URLs.
    url_path = "/".join(relative_path.parts)
    logger.debug("github_linkcode_resolve(domain=%s,info=%s,version=%s,next_version=%s): url_path → %s", domain, info, version, next_version, url_path)
    logger.debug("<<< Exiting github_linkcode_resolve(domain=%s,info=%s,version=%s,next_version=%s)", domain, info, version, next_version)
    return f"https://github.com/django/django/blob/{branch}/{url_path}#L{lineno}"
