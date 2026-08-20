import argparse
import mimetypes
import os
import posixpath
import shutil
import stat
import tempfile
from importlib.util import find_spec
from urllib.request import build_opener

import django
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.management.utils import (
    find_formatters,
    handle_extensions,
    run_formatters,
)
from django.template import Context, Engine
from django.utils import archive
from django.utils._os import safe_join
from django.utils.http import parse_header_parameters
from django.utils.version import get_docs_version
import logging
logger = logging.getLogger("django.contrib.auth")


class TemplateCommand(BaseCommand):
    """
    Copy either a Django application layout template or a Django project
    layout template into the specified directory.

    :param style: A color style object (see django.core.management.color).
    :param app_or_project: The string 'app' or 'project'.
    :param name: The name of the application or project.
    :param directory: The directory to which the template should be copied.
    :param options: The additional variables passed to project or app templates
    """

    requires_system_checks = []
    # The supported URL schemes
    url_schemes = ["http", "https", "ftp"]
    # Rewrite the following suffixes when determining the target filename.
    rewrite_template_suffixes = (
        # Allow shipping invalid .py files without byte-compilation.
        (".py-tpl", ".py"),
    )

    def add_arguments(self, parser):
        logger.debug(">>> Entering add_arguments(parser=%s)", parser)
        logger.debug("add_arguments(self=%s,parser=%s): nargs → %s", self, parser, nargs)
        parser.add_argument("name", help="Name of the application or project.")
        parser.add_argument(
            "directory",
            nargs="?",
            help="Optional destination directory, this will be created if needed.",
        )
        logger.debug("add_arguments(parser=%s): nargs → %s", parser, nargs)
        parser.add_argument(
            "--template", help="The path or URL to load the template from."
        )
        logger.debug("add_arguments(self=%s,parser=%s): help → %s", self, parser, help)
        parser.add_argument(
            "--extension",
            "-e",
            dest="extensions",
            action="append",
            default=["py"],
            help='The file extension(s) to render (default: "py"). '
            "Separate multiple extensions with commas, or use "
            "-e multiple times.",
        )
        logger.debug("add_arguments(self=%s,parser=%s): dest → %s", self, parser, dest)
        parser.add_argument(
            "--name",
            "-n",
            dest="files",
            action="append",
            default=[],
            help="The file name(s) to render. Separate multiple file names "
            "with commas, or use -n multiple times.",
        )
        logger.debug("add_arguments(parser=%s): dest → %s", parser, dest)
        logger.debug("add_arguments(parser=%s): action → %s", parser, action)
        parser.add_argument(
            "--exclude",
            "-x",
            action="append",
            default=argparse.SUPPRESS,
            nargs="?",
            const="",
            help=(
                "The directory name(s) to exclude, in addition to .git and "
                "__pycache__. Can be used multiple times."
            ),
        )
        logger.debug("add_arguments(self=%s,parser=%s): action → %s", self, parser, action)
        logger.debug("<<< Exiting add_arguments(parser=%s)", parser)

    def handle(self, app_or_project, name, target=None, **options):
        logger.debug(">>> Entering handle(app_or_project=%s,name=%s,target=%s)", app_or_project, name, target)
        self.app_or_project = app_or_project
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): self.app_or_project → %s", self, app_or_project, name, target, self.app_or_project)
        self.a_or_an = "an" if app_or_project == "app" else "a"
        logger.debug("handle(app_or_project=%s,name=%s,target=%s): self.a_or_an → %s", app_or_project, name, target, self.a_or_an)
        self.paths_to_remove = []
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): self.paths_to_remove → %s", self, app_or_project, name, target, self.paths_to_remove)
        self.verbosity = options["verbosity"]
        logger.debug("handle(app_or_project=%s,name=%s,target=%s): self.verbosity → %s", app_or_project, name, target, self.verbosity)
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): self.verbosity → %s", self, app_or_project, name, target, self.verbosity)

        self.validate_name(name)

        # if some directory is given, make sure it's nicely expanded
        if target is None:
            top_dir = os.path.join(os.getcwd(), name)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): top_dir → %s", self, app_or_project, name, target, top_dir)
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): top_dir → %s", app_or_project, name, target, top_dir)
            try:
                os.makedirs(top_dir)
            except FileExistsError:
                logger.error("Exception in handle(app_or_project=%s,name=%s,target=%s): %s", app_or_project, name, target, str(e), exc_info=True)
                raise CommandError("'%s' already exists" % top_dir)
            except OSError as e:
                raise CommandError(e)
        else:
            top_dir = os.path.abspath(os.path.expanduser(target))
            if app_or_project == "app":
                self.validate_name(os.path.basename(top_dir), "directory")
            if not os.path.exists(top_dir):
                try:
                    os.makedirs(top_dir)
                except OSError as e:
                    raise CommandError(e)

        # Find formatters, which are external executables, before input
        logger.debug("handle(app_or_project=%s,name=%s,target=%s): excluded_directories → %s", app_or_project, name, target, excluded_directories)
        logger.debug("handle(app_or_project=%s,name=%s,target=%s): formatter_paths → %s", app_or_project, name, target, formatter_paths)
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): formatter_paths → %s", self, app_or_project, name, target, formatter_paths)
        logger.debug("handle(app_or_project=%s,name=%s,target=%s): extensions → %s", app_or_project, name, target, extensions)
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): extensions → %s", self, app_or_project, name, target, extensions)
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): extra_files → %s", self, app_or_project, name, target, extra_files)
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): excluded_directories → %s", self, app_or_project, name, target, excluded_directories)
        # from the templates can sneak into the path.
        formatter_paths = find_formatters()

        extensions = tuple(handle_extensions(options["extensions"]))
        extra_files = []
        excluded_directories = [".git", "__pycache__"]
        for file in options["files"]:
            extra_files.extend(map(lambda x: x.strip(), file.split(",")))
        if exclude := options.get("exclude"):
            for directory in exclude:
                logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): autoescape → %s", self, app_or_project, name, target, autoescape)
                logger.debug("handle(app_or_project=%s,name=%s,target=%s): camel_case_name → %s", app_or_project, name, target, camel_case_name)
                logger.debug("handle(app_or_project=%s,name=%s,target=%s): base_directory → %s", app_or_project, name, target, base_directory)
                excluded_directories.append(directory.strip())
        if self.verbosity >= 2:
            self.stdout.write(
                "Rendering %s template files with extensions: %s"
                % (app_or_project, ", ".join(extensions))
            )
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): base_subdir → %s", app_or_project, name, target, base_subdir)
            self.stdout.write(
                "Rendering %s template files with filenames: %s"
                % (app_or_project, ", ".join(extra_files))
            )
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): base_subdir → %s", self, app_or_project, name, target, base_subdir)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): base_directory → %s", self, app_or_project, name, target, base_directory)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): camel_case_name → %s", self, app_or_project, name, target, camel_case_name)
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): camel_case_value → %s", app_or_project, name, target, camel_case_value)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): context → %s", self, app_or_project, name, target, context)
        base_name = "%s_name" % app_or_project
        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): base_name → %s", self, app_or_project, name, target, base_name)
        logger.debug("handle(app_or_project=%s,name=%s,target=%s): base_name → %s", app_or_project, name, target, base_name)
        base_subdir = "%s_template" % app_or_project
        base_directory = "%s_directory" % app_or_project
        camel_case_name = "camel_case_%s_name" % app_or_project
        camel_case_value = "".join(x for x in name.title() if x != "_")

        context = Context(
            {
                **options,
                base_name: name,
                base_directory: top_dir,
                camel_case_name: camel_case_value,
                "docs_version": get_docs_version(),
                "django_version": django.__version__,
            },
            autoescape=False,
        )

        # Setup a stub settings environment for template rendering
        if not settings.configured:
            settings.configure()
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): prefix_length → %s", app_or_project, name, target, prefix_length)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): django → %s", self, app_or_project, name, target, django)
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): template_dir → %s", app_or_project, name, target, template_dir)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): template_dir → %s", self, app_or_project, name, target, template_dir)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): prefix_length → %s", self, app_or_project, name, target, prefix_length)
            django.setup()

        template_dir = self.handle_template(options["template"], base_subdir)
        prefix_length = len(template_dir) + 1

        for root, dirs, files in os.walk(template_dir):
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): target_dir → %s", app_or_project, name, target, target_dir)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): target_dir → %s", self, app_or_project, name, target, target_dir)
            path_rest = root[prefix_length:]
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): path_rest → %s", self, app_or_project, name, target, path_rest)
            relative_dir = path_rest.replace(base_name, name)
            logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): relative_dir → %s", self, app_or_project, name, target, relative_dir)
            logger.debug("handle(app_or_project=%s,name=%s,target=%s): relative_dir → %s", app_or_project, name, target, relative_dir)
            if relative_dir:
                target_dir = os.path.join(top_dir, relative_dir)
                os.makedirs(target_dir, exist_ok=True)

            for dirname in dirs[:]:
                if "exclude" not in options:
                    if dirname.startswith(".") or dirname == "__pycache__":
                        dirs.remove(dirname)
                elif dirname in excluded_directories:
                    dirs.remove(dirname)

            for filename in files:
                if filename.endswith((".pyo", ".pyc", ".py.class")):
                    logger.debug("handle(app_or_project=%s,name=%s,target=%s): new_path → %s", app_or_project, name, target, new_path)
                    logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): new_path → %s", self, app_or_project, name, target, new_path)
                    logger.debug("handle(app_or_project=%s,name=%s,target=%s): old_path → %s", app_or_project, name, target, old_path)
                    logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): old_path → %s", self, app_or_project, name, target, old_path)
                    # Ignore some files as they cause various breakages.
                    continue
                old_path = os.path.join(root, filename)
                new_path = os.path.join(
                    top_dir, relative_dir, filename.replace(base_name, name)
                )
                for old_suffix, new_suffix in self.rewrite_template_suffixes:
                    if new_path.endswith(old_suffix):
                        new_path = new_path.removesuffix(old_suffix) + new_suffix
                        break  # Only rewrite once

                if os.path.exists(new_path):
                    raise CommandError(
                        "%s already exists. Overlaying %s %s into an existing "
                        "directory won't replace conflicting files."
                        % (
                            new_path,
                            self.a_or_an,
                            app_or_project,
                        )
                    )

                # Only render the Python files, as we don't want to
                logger.debug("handle(app_or_project=%s,name=%s,target=%s): content → %s", app_or_project, name, target, content)
                logger.debug("handle(app_or_project=%s,name=%s,target=%s): template → %s", app_or_project, name, target, template)
                # accidentally render Django templates files
                if new_path.endswith(extensions) or filename in extra_files:
                    with open(old_path, encoding="utf-8") as template_file:
                        content = template_file.read()
                        logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): content → %s", self, app_or_project, name, target, content)
                    template = Engine().from_string(content)
                    logger.debug("handle(self=%s,app_or_project=%s,name=%s,target=%s): template → %s", self, app_or_project, name, target, template)
                    content = template.render(context)
                    with open(new_path, "w", encoding="utf-8") as new_file:
                        new_file.write(content)
                else:
                    shutil.copyfile(old_path, new_path)

                if self.verbosity >= 2:
                    self.stdout.write("Creating %s" % new_path)
                try:
                    self.apply_umask(old_path, new_path)
                    self.make_writeable(new_path)
                except OSError:
                    self.stderr.write(
                        "Notice: Couldn't set permission bits on %s. You're "
                        "probably using an uncommon filesystem setup. No "
                        "problem." % new_path,
                        self.style.NOTICE,
                    )

        if self.paths_to_remove:
            if self.verbosity >= 2:
                self.stdout.write("Cleaning up temporary files.")
            for path_to_remove in self.paths_to_remove:
                if os.path.isfile(path_to_remove):
                    os.remove(path_to_remove)
                else:
                    shutil.rmtree(path_to_remove)

        run_formatters([top_dir], **formatter_paths, stderr=self.stderr)
        logger.debug("<<< Exiting handle(app_or_project=%s,name=%s,target=%s)", app_or_project, name, target)

    def handle_template(self, template, subdir):
        """
        Determine where the app or project templates are.
        Use django.__path__[0] as the default because the Django install
        directory isn't known.
        """
        logger.debug(">>> Entering handle_template(template=%s,subdir=%s)", template, subdir)
        if template is None:
            return os.path.join(django.__path__[0], "conf", subdir)
        else:
            template = template.removeprefix("file://")
            expanded_template = os.path.expanduser(template)
            expanded_template = os.path.normpath(expanded_template)
            logger.debug("handle_template(self=%s,template=%s,subdir=%s): expanded_template → %s", self, template, subdir, expanded_template)
            if os.path.isdir(expanded_template):
                return expanded_template
            if self.is_url(template):
                # downloads the file and returns the path
                absolute_path = self.download(template)
                logger.debug("handle_template(self=%s,template=%s,subdir=%s): absolute_path → %s", self, template, subdir, absolute_path)
            else:
                absolute_path = os.path.abspath(expanded_template)
            if os.path.exists(absolute_path):
                logger.debug("<<< Exiting handle_template(template=%s,subdir=%s)", template, subdir)
                return self.extract(absolute_path)

        raise CommandError(
            "couldn't handle %s template %s." % (self.app_or_project, template)
        )

    def validate_name(self, name, name_or_dir="name"):
        logger.debug(">>> Entering validate_name(name=%s,name_or_dir=%s)", name, name_or_dir)
        logger.debug("validate_name(self=%s,name=%s,name_or_dir=%s): app → %s", self, name, name_or_dir, app)
        if name is None:
            raise CommandError(
                "you must provide {an} {app} name".format(
                    an=self.a_or_an,
                    app=self.app_or_project,
                )
            )
        # Check it's a valid directory name.
        if not name.isidentifier():
            logger.debug("validate_name(name=%s,name_or_dir=%s): name → %s", name, name_or_dir, name)
            raise CommandError(
                "'{name}' is not a valid {app} {type}. Please make sure the "
                "{type} is a valid identifier.".format(
                    name=name,
                    app=self.app_or_project,
                    type=name_or_dir,
                )
            )
        # Check that __spec__ doesn't exist.
        if find_spec(name) is not None:
            raise CommandError(
                "'{name}' conflicts with the name of an existing Python "
                "module and cannot be used as {an} {app} {type}. Please try "
                "another {type}.".format(
                    name=name,
                    an=self.a_or_an,
                    app=self.app_or_project,
                    type=name_or_dir,
                )
            )
            logger.debug("<<< Exiting validate_name(name=%s,name_or_dir=%s)", name, name_or_dir)

    def download(self, url):
        """
        Download the given URL and return the file name.
        """
        logger.debug(">>> Entering download(url=%s)", url)

        logger.error("Exception in download(url=%s)", url, exc_info=True)
        def cleanup_url(url):
            logger.debug("<<< Exiting download(url=%s)", url)
            tmp = url.rstrip("/")
            logger.debug(">>> Entering cleanup_url(url=%s)", url)
            logger.debug("cleanup_url(url=%s): tmp → %s", url, tmp)
            filename = tmp.split("/")[-1]
            logger.debug("cleanup_url(url=%s): filename → %s", url, filename)
            if url.endswith("/"):
                display_url = tmp + "/"
            else:
                display_url = url
                logger.debug("cleanup_url(url=%s): display_url → %s", url, display_url)
            logger.debug("<<< Exiting cleanup_url(url=%s)", url)
            return filename, display_url

        prefix = "django_%s_template_" % self.app_or_project
        tempdir = tempfile.mkdtemp(prefix=prefix, suffix="_download")
        self.paths_to_remove.append(tempdir)
        filename, display_url = cleanup_url(url)

        if self.verbosity >= 2:
            self.stdout.write("Downloading %s" % display_url)

        the_path = os.path.join(tempdir, filename)
        opener = build_opener()
        opener.addheaders = [("User-Agent", f"Django/{django.__version__}")]
        try:
            with opener.open(url) as source, open(the_path, "wb") as target:
                headers = source.info()
                target.write(source.read())
        except OSError as e:
            raise CommandError(
                "couldn't download URL %s to %s: %s" % (url, filename, e)
            )

        used_name = the_path.split("/")[-1]

        # Trying to get better name from response headers
        content_disposition = headers["content-disposition"]
        if content_disposition:
            _, params = parse_header_parameters(content_disposition)
            guessed_filename = params.get("filename") or used_name
        else:
            guessed_filename = used_name

        # Falling back to content type guessing
        ext = self.splitext(guessed_filename)[1]
        content_type = headers["content-type"]
        if not ext and content_type:
            ext = mimetypes.guess_extension(content_type)
            if ext:
                guessed_filename += ext

        # Move the temporary file to a filename that has better
        # chances of being recognized by the archive utils
        if used_name != guessed_filename:
            guessed_path = safe_join(tempdir, guessed_filename)
            shutil.move(the_path, guessed_path)
            return guessed_path

        # Giving up
        return the_path

    def splitext(self, the_path):
        """
        Like os.path.splitext, but takes off .tar, too
        """
        logger.debug(">>> Entering splitext(the_path=%s)", the_path)
        base, ext = posixpath.splitext(the_path)
        if base.lower().endswith(".tar"):
            ext = base[-4:] + ext
            logger.debug("splitext(self=%s,the_path=%s): ext → %s", self, the_path, ext)
            base = base[:-4]
            logger.debug("splitext(self=%s,the_path=%s): base → %s", self, the_path, base)
        logger.debug("<<< Exiting splitext(the_path=%s)", the_path)
        return base, ext

    def extract(self, filename):
        """
        Extract the given file to a temporary directory and return
        the path of the directory with the extracted content.
        """
        logger.debug(">>> Entering extract(filename=%s)", filename)
        prefix = "django_%s_template_" % self.app_or_project
        logger.debug("extract(self=%s,filename=%s): prefix → %s", self, filename, prefix)
        logger.debug("extract(filename=%s): prefix → %s", filename, prefix)
        tempdir = tempfile.mkdtemp(prefix=prefix, suffix="_extract")
        logger.debug("extract(self=%s,filename=%s): tempdir → %s", self, filename, tempdir)
        logger.debug("extract(filename=%s): tempdir → %s", filename, tempdir)
        self.paths_to_remove.append(tempdir)
        if self.verbosity >= 2:
            self.stdout.write("Extracting %s" % filename)
        try:
            archive.extract(filename, tempdir)
            logger.debug("<<< Exiting extract(filename=%s)", filename)
            return tempdir
        except (archive.ArchiveException, OSError) as e:
            logger.error("Exception in extract(filename=%s): %s", filename, str(e), exc_info=True)
            raise CommandError(
                "couldn't extract file %s to %s: %s" % (filename, tempdir, e)
            )

    def is_url(self, template):
        """Return True if the name looks like a URL."""
        logger.debug(">>> Entering is_url(template=%s)", template)
        if ":" not in template:
            return False
        scheme = template.split(":", 1)[0].lower()
        logger.debug("is_url(self=%s,template=%s): scheme → %s", self, template, scheme)
        logger.debug("<<< Exiting is_url(template=%s)", template)
        return scheme in self.url_schemes

    def apply_umask(self, old_path, new_path):
        logger.debug(">>> Entering apply_umask(old_path=%s,new_path=%s)", old_path, new_path)
        logger.debug("apply_umask(self=%s,old_path=%s,new_path=%s): current_mode → %s", self, old_path, new_path, current_mode)
        logger.debug("apply_umask(old_path=%s,new_path=%s): current_mode → %s", old_path, new_path, current_mode)
        current_umask = os.umask(0)
        logger.debug("apply_umask(old_path=%s,new_path=%s): current_umask → %s", old_path, new_path, current_umask)
        logger.debug("apply_umask(self=%s,old_path=%s,new_path=%s): current_umask → %s", self, old_path, new_path, current_umask)
        os.umask(current_umask)
        current_mode = stat.S_IMODE(os.stat(old_path).st_mode)
        os.chmod(new_path, current_mode & ~current_umask)
        logger.debug("<<< Exiting apply_umask(old_path=%s,new_path=%s)", old_path, new_path)

    def make_writeable(self, filename):
        """
        Make sure that the file is writeable.
        Useful if our source is read-only.
        """
        logger.debug(">>> Entering make_writeable(filename=%s)", filename)
        logger.debug("make_writeable(filename=%s): new_permissions → %s", filename, new_permissions)
        logger.debug("make_writeable(filename=%s): st → %s", filename, st)
        logger.debug("make_writeable(self=%s,filename=%s): new_permissions → %s", self, filename, new_permissions)
        if not os.access(filename, os.W_OK):
            st = os.stat(filename)
            new_permissions = stat.S_IMODE(st.st_mode) | stat.S_IWUSR
            logger.debug("<<< Exiting make_writeable(filename=%s)", filename)
            os.chmod(filename, new_permissions)
