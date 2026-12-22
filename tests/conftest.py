"""Register profiles before the Hypothesis plugin processes --hypothesis-profile."""

from hypothesis import Phase, settings

for name, budget in (("level1", 100), ("level2", 1000)):
    settings.register_profile(
        name,
        parent=settings.get_profile("default"),
        max_examples=budget,
        derandomize=False,
        database=None,
        deadline=None,
        phases=(Phase.explicit, Phase.generate, Phase.target, Phase.shrink),
        suppress_health_check=(),
    )

settings.load_profile("level1")
