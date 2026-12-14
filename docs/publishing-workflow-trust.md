# Publishing workflow trust boundaries

The Docker workflow publishes to GHCR on pushes to main or matching version
tags, with package write access. GitHub Pages builds the book and deploys it
on main pushes or manual dispatch, using Pages and identity-token permissions.
Neither pull-request validation nor action pinning proves a live publication.
These workflows must preserve their token access where needed; checkout does
not persist repository credentials in either build.

Action references are pinned to full commits to reduce tag-movement risk, not
to certify their security. The Pages build also downloads an mdBook release
tarball and does not currently verify a checksum or signature; action pins do
not secure that separate download. Before merging publishing changes, review
and test their trust boundaries without creating a tag or publishing a release
as an incidental test.
