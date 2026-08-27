# Publishing StudyPype

StudyPype keeps the LRZ GitLab repository as `origin`. Add the public GitHub
repository as a second remote and publish the existing history:

```bash
git remote add github https://github.com/Maierhofer-Technology/studypype.git
git push github main --tags
```

## One-time GitHub and PyPI setup

1. Create a PyPI account, verify its email address, enable two-factor
   authentication, and store the recovery codes safely.
2. In the GitHub repository, open **Settings > Environments**, create an
   environment named exactly `pypi`, and add a required reviewer. Restrict its
   deployment tags to the release pattern `v*` if that option is available for
   the repository plan. If the release author is also the only reviewer, leave
   **Prevent self-review** disabled so that the deployment can be approved.
3. In PyPI, open **Account settings > Publishing** and create a pending GitHub
   Trusted Publisher with these exact values:

   | Field | Value |
   | --- | --- |
   | PyPI project name | `studypype` |
   | GitHub owner | `Maierhofer-Technology` |
   | Repository name | `studypype` |
   | Workflow filename | `publish-to-pypi.yml` |
   | Environment name | `pypi` |

4. In GitHub, protect release tags with a repository ruleset matching `v*` so
   only trusted maintainers can create or update them.

The publisher uses OpenID Connect (OIDC). Do not create or store a PyPI API
token in GitHub.

The package name currently appears to be available, but PyPI names are secured
only when the first release is successfully published.

## Release checklist

1. Update `version` in `pyproject.toml` and keep the version and release date in
   `CITATION.cff` in sync. PyPI does not allow an uploaded version to be
   replaced.
2. Run the local checks:

   ```bash
   uv run python -m unittest discover -s tests -v
   uv build
   uvx twine check --strict dist/*
   ```

3. Commit and push the release changes.
4. Create and push a stable semantic-version tag matching the package version
   exactly, prefixed with `v`, for example `v3.0.0`:

   ```bash
   git tag -s v3.0.0 -m "StudyPype 3.0.0"
   git push github v3.0.0
   ```

   If signed tags are not configured, use an annotated tag with `git tag -a`.
5. Open the resulting GitHub Actions run. After the build job succeeds, review
   and approve the deployment to the `pypi` environment.
6. Confirm that `https://pypi.org/project/studypype/` contains both the wheel
   and source distribution. You can then create a GitHub Release for the same
   tag if desired.

Pushing the tag starts `.github/workflows/publish-to-pypi.yml` automatically;
creating a GitHub Release is optional and does not trigger a second upload. The
workflow accepts stable tags in the exact form `vMAJOR.MINOR.PATCH`, rejects
leading zeroes, verifies that the tag matches the package version, runs the test
suite, builds both the source distribution and wheel, validates their metadata,
stores them as a GitHub Actions artifact, and uploads them through the trusted
publisher.

For the first upload, the pending publisher creates the PyPI project and then
becomes its regular Trusted Publisher. A pending publisher does not reserve the
package name before that successful first upload.

## Release safety

- Keep the GitHub `pypi` environment restricted to trusted maintainers.
- Require manual approval for every production deployment.
- Require the regular CI workflow on the default branch before merging.
- Never publish from an unreviewed fork or pull request.
- Never delete and recreate a public version; increment the version instead.

Official references:

- [Creating a PyPI project with a Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
- [Publishing with a Trusted Publisher](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
- [Publishing distributions with GitHub Actions](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)
