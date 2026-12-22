# Contributing

## Development

```shell
make install
make test
make lint
make coverage
```

An LLM-oriented API summary is packaged as `d42_refine/llms.txt`.

## Release

Base version lives in `d42_refine/version`. CI appends `EXT_VERSION` (`a1`,
`b1`, `rc1`) to it.

```shell
make tag          # v0.1.0
make tag-alpha    # v0.1.0a1
make tag-beta
make tag-rc
make push-tags
```

Publishing uses GitHub OIDC trusted publishing, no PyPI token. Alpha can be
published manually: Actions → Check and publish → Run workflow → Publish alpha.
Configure the PyPI trusted publisher environment as `manual-gate` for it.
