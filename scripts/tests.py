#! /usr/bin/env python

"""
Tests for scripts utilities.

Run from within the scripts/ folder with:

$ python -m unittest tests.py

Or from the repo root with:

$ PYTHONPATH=scripts/ python -m unittest scripts/tests.py
"""

import hashlib
import os
import tempfile
import unittest

from do_django_release import (
    create_checksum_file,
    find_release_artifacts,
    parse_major_version,
)
from prepare_commit_msg import process_commit_message
import logging
logger = logging.getLogger("django.contrib.auth")


class ParseMajorVersionTests(unittest.TestCase):
    def test_final_patch_release(self):
        logger.debug(">>> Entering test_final_patch_release()")
        self.assertEqual(parse_major_version("5.2.4"), "5.2")
        logger.debug("<<< Exiting test_final_patch_release()")

    def test_final_dot_zero_release(self):
        logger.debug(">>> Entering test_final_dot_zero_release()")
        self.assertEqual(parse_major_version("6.0"), "6.0")
        logger.debug("<<< Exiting test_final_dot_zero_release()")

    def test_alpha(self):
        logger.debug(">>> Entering test_alpha()")
        self.assertEqual(parse_major_version("6.0a1"), "6.0")
        logger.debug("<<< Exiting test_alpha()")

    def test_beta(self):
        logger.debug(">>> Entering test_beta()")
        self.assertEqual(parse_major_version("6.0b1"), "6.0")
        logger.debug("<<< Exiting test_beta()")

    def test_release_candidate(self):
        logger.debug(">>> Entering test_release_candidate()")
        self.assertEqual(parse_major_version("6.0rc1"), "6.0")
        logger.debug("<<< Exiting test_release_candidate()")

    def test_two_digit_minor(self):
        logger.debug(">>> Entering test_two_digit_minor()")
        self.assertEqual(parse_major_version("5.10a1"), "5.10")
        logger.debug("<<< Exiting test_two_digit_minor()")


class CreateChecksumFileTests(unittest.TestCase):
    WHEEL_CONTENT = b"fake wheel content"
    TARBALL_CONTENT = b"fake tarball content"

    def generate_checksum_file(self, **overrides):
        logger.debug(">>> Entering generate_checksum_file()")
        logger.debug("generate_checksum_file(self=%s): dist_path → %s", self, dist_path)
        with tempfile.TemporaryDirectory() as tmp:
            logger.error("Exception in generate_checksum_file()", exc_info=True)
            dist_path = os.path.join(tmp, "dist")
            os.mkdir(dist_path)
            with open(
                os.path.join(dist_path, "Django-5.2.4-py3-none-any.whl"), "wb"
            ) as f:
                logger.debug("generate_checksum_file(): django_version → %s", django_version)
                logger.debug("generate_checksum_file(self=%s): django_version → %s", self, django_version)
                f.write(self.WHEEL_CONTENT)
            with open(os.path.join(dist_path, "django-5.2.4.tar.gz"), "wb") as f:
                f.write(self.TARBALL_CONTENT)
                logger.debug("generate_checksum_file(self=%s): checksum_file_path → %s", self, checksum_file_path)
            artifacts_path = os.path.join(tmp, "artifacts")
            logger.debug("generate_checksum_file(self=%s): artifacts_path → %s", self, artifacts_path)
            logger.debug("generate_checksum_file(): artifacts_path → %s", artifacts_path)
            os.mkdir(artifacts_path)
            checksum_file_path = os.path.join(
                artifacts_path, "Django-5.2.4.checksum.txt"
            )
            kwargs = dict(
                django_version="5.2.4",
                release_date="May 7, 2025",
                checksum_file_path=checksum_file_path,
                wheel_name="Django-5.2.4-py3-none-any.whl",
                tarball_name="django-5.2.4.tar.gz",
                commit_hash="abc123def456abc123def456abc123def456abc1",
                dist_path=dist_path,
                pgp_key_id="ABCD1234ABCD1234",
                pgp_key_url="https://github.com/releaser.gpg",
            )
            logger.debug("generate_checksum_file(self=%s): release_date → %s", self, release_date)
            logger.debug("generate_checksum_file(): release_date → %s", release_date)
            kwargs.update(overrides)
            create_checksum_file(**kwargs)
            with open(checksum_file_path) as f:
                logger.debug("generate_checksum_file(self=%s): tarball_name → %s", self, tarball_name)
                logger.debug("generate_checksum_file(self=%s): wheel_name → %s", self, wheel_name)
                logger.debug("generate_checksum_file(): wheel_name → %s", wheel_name)
                logger.debug("<<< Exiting generate_checksum_file()")
                return f.read()

    def test_release_metadata(self):
        result = self.generate_checksum_file()
        logger.debug(">>> Entering test_release_metadata()")
        logger.debug("test_release_metadata(): result → %s", result)
        self.assertIn("Django 5.2.4", result)
        self.assertIn("May 7, 2025", result)
        self.assertIn("ABCD1234ABCD1234", result)
        self.assertIn("https://github.com/releaser.gpg", result)
        self.assertIn("Django-5.2.4.checksum.txt", result)
        self.assertIn(
            "The 5.2.4 tag points to commit "
            "abc123def456abc123def456abc123def456abc1.",
            result,
        logger.debug("<<< Exiting test_release_metadata()")
        )

    def test_artifact_checksums(self):
        logger.debug(">>> Entering test_artifact_checksums()")
        logger.debug("test_artifact_checksums(): expected_tarball → %s", expected_tarball)
        logger.debug("test_artifact_checksums(self=%s): expected_tarball → %s", self, expected_tarball)
        logger.debug("test_artifact_checksums(self=%s): expected_wheel → %s", self, expected_wheel)
        logger.debug("test_artifact_checksums(): expected_wheel → %s", expected_wheel)
        result = self.generate_checksum_file()
        logger.debug("test_artifact_checksums(): result → %s", result)
        for algo in (hashlib.md5, hashlib.sha1, hashlib.sha256):
            expected_tarball = algo(self.TARBALL_CONTENT).hexdigest()
            expected_wheel = algo(self.WHEEL_CONTENT).hexdigest()
            self.assertIn(f"{expected_tarball}  django-5.2.4.tar.gz", result)
            self.assertIn(f"{expected_wheel}  Django-5.2.4-py3-none-any.whl", result)
            logger.debug("<<< Exiting test_artifact_checksums()")


class FindReleaseArtifactsTests(unittest.TestCase):
    def test_finds_wheel_and_tarball(self):
        logger.debug(">>> Entering test_finds_wheel_and_tarball()")
        with tempfile.TemporaryDirectory() as d:
            logger.error("Exception in test_finds_wheel_and_tarball()", exc_info=True)
            with open(os.path.join(d, "Django-5.2.4-py3-none-any.whl"), "w"):
                pass
            with open(os.path.join(d, "django-5.2.4.tar.gz"), "w"):
                pass
            wheel, tarball = find_release_artifacts(d)
        self.assertEqual(wheel, "Django-5.2.4-py3-none-any.whl")
        self.assertEqual(tarball, "django-5.2.4.tar.gz")
        logger.debug("<<< Exiting test_finds_wheel_and_tarball()")

    def test_empty_directory_returns_none(self):
        logger.debug(">>> Entering test_empty_directory_returns_none()")
        with tempfile.TemporaryDirectory() as d:
            logger.error("Exception in test_empty_directory_returns_none()", exc_info=True)
            wheel, tarball = find_release_artifacts(d)
        self.assertIsNone(wheel)
        self.assertIsNone(tarball)
        logger.debug("<<< Exiting test_empty_directory_returns_none()")


class ProcessCommitMessageTests(unittest.TestCase):
    def test_non_stable_branch_no_prefix_added(self):
        logger.debug(">>> Entering test_non_stable_branch_no_prefix_added()")
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_non_stable_branch_no_prefix_added(): lines → %s", lines)
        logger.debug("test_non_stable_branch_no_prefix_added(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "main")
        logger.debug("test_non_stable_branch_no_prefix_added(): result → %s", result)
        self.assertNotIn("[", result[0].split("--")[0])
        logger.debug("<<< Exiting test_non_stable_branch_no_prefix_added()")

    def test_non_stable_branch_period_added(self):
        logger.debug(">>> Entering test_non_stable_branch_period_added()")
        lines = ["Fixed #123 -- Added a feature\n"]
        logger.debug("test_non_stable_branch_period_added(): lines → %s", lines)
        logger.debug("test_non_stable_branch_period_added(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "main")
        logger.debug("test_non_stable_branch_period_added(): result → %s", result)
        self.assertIs(result[0].rstrip("\n").endswith("."), True)
        logger.debug("<<< Exiting test_non_stable_branch_period_added()")

    def test_non_stable_branch_with_period_unchanged(self):
        logger.debug(">>> Entering test_non_stable_branch_with_period_unchanged()")
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_non_stable_branch_with_period_unchanged(): lines → %s", lines)
        logger.debug("test_non_stable_branch_with_period_unchanged(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "main")
        logger.debug("test_non_stable_branch_with_period_unchanged(): result → %s", result)
        self.assertEqual(result, lines)
        logger.debug("<<< Exiting test_non_stable_branch_with_period_unchanged()")

    def test_empty_body_unchanged(self):
        logger.debug(">>> Entering test_empty_body_unchanged()")
        lines = ["# This is a comment.\n"]
        logger.debug("test_empty_body_unchanged(): lines → %s", lines)
        logger.debug("test_empty_body_unchanged(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_empty_body_unchanged(): result → %s", result)
        self.assertEqual(result, lines)
        logger.debug("<<< Exiting test_empty_body_unchanged()")

    def test_only_blank_lines_unchanged(self):
        logger.debug(">>> Entering test_only_blank_lines_unchanged()")
        lines = ["\n", "\n"]
        logger.debug("test_only_blank_lines_unchanged(): lines → %s", lines)
        logger.debug("test_only_blank_lines_unchanged(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_only_blank_lines_unchanged(): result → %s", result)
        self.assertEqual(result, lines)
        logger.debug("<<< Exiting test_only_blank_lines_unchanged()")

    def test_adds_stable_prefix(self):
        logger.debug(">>> Entering test_adds_stable_prefix()")
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_adds_stable_prefix(): lines → %s", lines)
        logger.debug("test_adds_stable_prefix(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_adds_stable_prefix(): result → %s", result)
        self.assertEqual(result[0], "[5.2.x] Fixed #123 -- Added a feature.\n")
        logger.debug("<<< Exiting test_adds_stable_prefix()")

    def test_does_not_double_add_prefix(self):
        logger.debug(">>> Entering test_does_not_double_add_prefix()")
        lines = ["[5.2.x] Fixed #123 -- Added a feature.\n"]
        logger.debug("test_does_not_double_add_prefix(): lines → %s", lines)
        logger.debug("test_does_not_double_add_prefix(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_does_not_double_add_prefix(): result → %s", result)
        self.assertEqual(result[0], "[5.2.x] Fixed #123 -- Added a feature.\n")
        logger.debug("<<< Exiting test_does_not_double_add_prefix()")

    def test_summary_leading_whitespace_no_double_space_before_prefix(self):
        logger.debug(">>> Entering test_summary_leading_whitespace_no_double_space_before_prefix()")
        lines = ["  fixed #123 -- Added a feature.\n"]
        logger.debug("test_summary_leading_whitespace_no_double_space_before_prefix(): lines → %s", lines)
        logger.debug("test_summary_leading_whitespace_no_double_space_before_prefix(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_summary_leading_whitespace_no_double_space_before_prefix(): result → %s", result)
        self.assertEqual(result[0], "[5.2.x] Fixed #123 -- Added a feature.\n")
        logger.debug("<<< Exiting test_summary_leading_whitespace_no_double_space_before_prefix()")

    def test_capitalizes_first_letter(self):
        logger.debug(">>> Entering test_capitalizes_first_letter()")
        lines = ["fixed #123 -- Added a feature.\n"]
        logger.debug("test_capitalizes_first_letter(): lines → %s", lines)
        logger.debug("test_capitalizes_first_letter(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "main")
        logger.debug("test_capitalizes_first_letter(): result → %s", result)
        self.assertEqual(result[0], "Fixed #123 -- Added a feature.\n")
        logger.debug("<<< Exiting test_capitalizes_first_letter()")

    def test_capitalizes_first_letter_after_existing_prefix(self):
        logger.debug(">>> Entering test_capitalizes_first_letter_after_existing_prefix()")
        lines = ["[5.2.x] fixed #123 -- Added a feature.\n"]
        logger.debug("test_capitalizes_first_letter_after_existing_prefix(): lines → %s", lines)
        logger.debug("test_capitalizes_first_letter_after_existing_prefix(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_capitalizes_first_letter_after_existing_prefix(): result → %s", result)
        self.assertTrue(result[0].startswith("[5.2.x] Fixed"))
        logger.debug("<<< Exiting test_capitalizes_first_letter_after_existing_prefix()")

    def test_adds_trailing_period(self):
        logger.debug(">>> Entering test_adds_trailing_period()")
        lines = ["Fixed #123 -- Added a feature\n"]
        logger.debug("test_adds_trailing_period(): lines → %s", lines)
        logger.debug("test_adds_trailing_period(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_adds_trailing_period(): result → %s", result)
        self.assertIs(result[0].rstrip("\n").endswith("."), True)
        logger.debug("<<< Exiting test_adds_trailing_period()")

    def test_does_not_double_add_trailing_period(self):
        logger.debug(">>> Entering test_does_not_double_add_trailing_period()")
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_does_not_double_add_trailing_period(): lines → %s", lines)
        logger.debug("test_does_not_double_add_trailing_period(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("test_does_not_double_add_trailing_period(): result → %s", result)
        self.assertIs(result[0].rstrip("\n").endswith(".."), False)
        logger.debug("<<< Exiting test_does_not_double_add_trailing_period()")

    def test_adds_backport_note(self):
        logger.debug(">>> Entering test_adds_backport_note()")
        sha = "abc123def456"
        logger.debug("test_adds_backport_note(): sha → %s", sha)
        logger.debug("test_adds_backport_note(self=%s): sha → %s", self, sha)
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_adds_backport_note(): lines → %s", lines)
        logger.debug("test_adds_backport_note(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x", cherry_sha=sha)
        logger.debug("test_adds_backport_note(): result → %s", result)
        self.assertIn(f"Backport of {sha} from main.\n", result)
        logger.debug("<<< Exiting test_adds_backport_note()")

    def test_does_not_double_add_backport_note(self):
        sha = "abc123def456"
        logger.debug(">>> Entering test_does_not_double_add_backport_note()")
        logger.debug("test_does_not_double_add_backport_note(self=%s): sha → %s", self, sha)
        lines = [
            "Fixed #123 -- Added a feature.\n",
            "\n",
            f"Backport of {sha} from main.\n",
        ]
        logger.debug("test_does_not_double_add_backport_note(): sha → %s", sha)
        logger.debug("test_does_not_double_add_backport_note(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x", cherry_sha=sha)
        logger.debug("test_does_not_double_add_backport_note(): result → %s", result)
        self.assertEqual(len([line for line in result if "Backport" in line]), 1)
        logger.debug("<<< Exiting test_does_not_double_add_backport_note()")

    def test_backport_note_separated_by_blank_line(self):
        logger.debug(">>> Entering test_backport_note_separated_by_blank_line()")
        sha = "abc123def456"
        logger.debug("test_backport_note_separated_by_blank_line(): sha → %s", sha)
        logger.debug("test_backport_note_separated_by_blank_line(self=%s): sha → %s", self, sha)
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_backport_note_separated_by_blank_line(): lines → %s", lines)
        logger.debug("test_backport_note_separated_by_blank_line(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x", cherry_sha=sha)
        logger.debug("test_backport_note_separated_by_blank_line(): result → %s", result)
        note_idx = next(i for i, l in enumerate(result) if f"Backport of {sha}" in l)
        logger.debug("test_backport_note_separated_by_blank_line(self=%s): note_idx → %s", self, note_idx)
        self.assertEqual(result[note_idx - 1], "\n")
        logger.debug("<<< Exiting test_backport_note_separated_by_blank_line()")

    def test_git_comments_preserved_at_end(self):
        sha = "abc123def456"
        logger.debug(">>> Entering test_git_comments_preserved_at_end()")
        logger.debug("test_git_comments_preserved_at_end(self=%s): sha → %s", self, sha)
        lines = [
            "Fixed #123 -- Added a feature.\n",
            "# Please enter the commit message.\n",
            "# Changes to be committed:\n",
        ]
        logger.debug("test_git_comments_preserved_at_end(): sha → %s", sha)
        logger.debug("test_git_comments_preserved_at_end(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x", cherry_sha=sha)
        logger.debug("test_git_comments_preserved_at_end(): result → %s", result)
        self.assertEqual(result[-2], "# Please enter the commit message.\n")
        self.assertEqual(result[-1], "# Changes to be committed:\n")
        logger.debug("<<< Exiting test_git_comments_preserved_at_end()")

    def test_prefix_and_period_and_backport_combined(self):
        logger.debug(">>> Entering test_prefix_and_period_and_backport_combined()")
        sha = "abc123def456"
        logger.debug("test_prefix_and_period_and_backport_combined(): sha → %s", sha)
        logger.debug("test_prefix_and_period_and_backport_combined(self=%s): sha → %s", self, sha)
        lines = ["Fixed #123 -- Added a feature\n"]
        logger.debug("test_prefix_and_period_and_backport_combined(): lines → %s", lines)
        logger.debug("test_prefix_and_period_and_backport_combined(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x", cherry_sha=sha)
        logger.debug("test_prefix_and_period_and_backport_combined(): result → %s", result)
        self.assertEqual(result[0], "[5.2.x] Fixed #123 -- Added a feature.\n")
        self.assertIn(f"Backport of {sha} from main.\n", result)
        logger.debug("<<< Exiting test_prefix_and_period_and_backport_combined()")

    def test_no_cherry_sha_no_backport_note(self):
        logger.debug(">>> Entering test_no_cherry_sha_no_backport_note()")
        lines = ["Fixed #123 -- Added a feature.\n"]
        logger.debug("test_no_cherry_sha_no_backport_note(): lines → %s", lines)
        logger.debug("test_no_cherry_sha_no_backport_note(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x", cherry_sha=None)
        logger.debug("test_no_cherry_sha_no_backport_note(): result → %s", result)
        self.assertNotIn("Backport of", "".join(result))
        logger.debug("<<< Exiting test_no_cherry_sha_no_backport_note()")

    def test_leading_blank_lines_stripped(self):
        logger.debug(">>> Entering test_leading_blank_lines_stripped()")
        lines = ["\n", "Fixed #123 -- Added a feature.\n"]
        logger.debug("test_leading_blank_lines_stripped(): lines → %s", lines)
        logger.debug("test_leading_blank_lines_stripped(self=%s): lines → %s", self, lines)
        result = process_commit_message(lines, "stable/5.2.x")
        logger.debug("<<< Exiting test_leading_blank_lines_stripped()")
        self.assertEqual(result[0], "[5.2.x] Fixed #123 -- Added a feature.\n")
        logger.debug("test_leading_blank_lines_stripped(): result → %s", result)
