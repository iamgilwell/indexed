# Coding conventions

## Prefer class-based over function-based
Always use class-based constructs as much as possible.
- Use class-based views (Django CBVs / DRF `APIView`, `ViewSet`, generic views) instead of function-based views.
- Express reusable logic as classes, not standalone functions, where it's a reasonable fit.

## Use mixins
Factor shared behavior into mixins and compose them, rather than duplicating logic across classes.
- Build views, serializers, and models from focused, single-purpose mixins.
- Keep each mixin small and orthogonal so they combine cleanly.

## Use enums for fixed value sets
Always model fixed sets of values as enums instead of bare strings or constants.
- For model/serializer fields use Django `TextChoices` (or `IntegerChoices`).
- For non-model constants use `enum.Enum` / `enum.StrEnum` / `enum.IntEnum`.
- Example — Gender:

```python
from django.db import models


class Gender(models.TextChoices):
    MALE = "MALE", "Male"
    FEMALE = "FEMALE", "Female"


class Person(models.Model):
    gender = models.CharField(max_length=6, choices=Gender.choices)
```

## Always use type hints
Type-annotate everything: function/method arguments, return types, class attributes, and module-level constants.
- Annotate return types explicitly, including `-> None`.
- Prefer modern syntax (Python 3.12): `list[str]`, `dict[str, int]`, `str | None` (not `Optional`/`Typing.List`).
- Use `from __future__ import annotations` where it helps avoid import cycles / forward-ref quoting.
- Type model managers, querysets (`QuerySet[Person]`), and DRF serializer methods.
- Use `TypedDict`, `Protocol`, `Literal`, and type aliases instead of loose `dict`/`Any`.
- Avoid `Any`; if unavoidable, isolate and comment why.

```python
def get_active_people(gender: Gender | None = None) -> QuerySet[Person]:
    qs = Person.objects.filter(is_active=True)
    if gender is not None:
        qs = qs.filter(gender=gender)
    return qs
```

## Naming & structure
- `snake_case` for functions/variables/modules, `PascalCase` for classes, `UPPER_SNAKE_CASE` for constants/enum members.
- One responsibility per class/function; keep functions short.
- Keep business logic out of views — push it into services, model methods, or managers.
- Use custom model `Manager`/`QuerySet` classes for reusable query logic instead of repeating filters.

## Docstrings & comments
- Add concise docstrings to public classes, methods, and modules.
- Comment the *why*, not the *what*. Don't restate the code.

## Constants & configuration
- No magic numbers or hardcoded strings — name them as constants or enums.
- Read environment-specific values from settings/env, never hardcode secrets, URLs, or paths.

## Error handling
- Catch specific exceptions, never bare `except:`.
- Raise meaningful, typed exceptions; define custom exception classes when it adds clarity.
- Fail loudly during development; don't silently swallow errors.

## App architecture — decoupled apps (IMPORTANT)
- **No app imports another app's Python.** Cross-app references use string FKs (`"agencies.Agency"`) and `AUTH_USER_MODEL`. When one app's code needs another's model at runtime, resolve it lazily with `django.apps.apps.get_model("app", "Model")` — never a top-level import.
- **`base/` is a dependency-free leaf**: abstract base models (`UUIDPrimaryKeyModel`, `TimeStampedModel`, `AuditModel`, `SoftDeleteModel`) and generic querysets/managers (`AgencyScopedManager`) only. It contains no concrete models, no domain enums, and is NOT in `INSTALLED_APPS`. `base` never imports a domain app.
- **Each app owns its enums** in `app/enums.py` (`TextChoices`). Don't centralize domain enums into a shared module; if another app seems to need one, model the relationship instead (e.g. `search` reads `modality` off the linked sample).
- **All REST API code lives in the `apis` app** — serializers, viewsets, routers, URLs, API permissions, pagination. Domain apps (`agencies`, `accounts`, `biometrics`, `search`) contain NO DRF views or serializers. `apis` is the one composition root allowed to import across domain apps.
- Directional dependencies are fine (`apis` → all; `search` → `biometrics` via string FK); circular/sideways imports are not.

## pgvector embeddings
- Store biometric embeddings in `pgvector.django.VectorField(dimensions=...)`; index with `HnswIndex(..., opclasses=["vector_cosine_ops"])`.
- The biometrics initial migration must run `pgvector.django.VectorExtension()` as its first operation (before any vector column is created).
- Embedding dimensions are settings-driven (`FACE_EMBEDDING_DIM`, `FINGERPRINT_EMBEDDING_DIM`); changing them requires a migration.

## Django/DRF specifics
- Use serializers for all input/output validation; validate in serializers, not views.
- Use `select_related`/`prefetch_related` to avoid N+1 queries.
- Wrap multi-write operations in `transaction.atomic`.
- Keep migrations in sync with model changes; never edit applied migrations.
- Use `ViewSet` + routers over hand-wired URLs where it fits.

## Immutability & data modeling
- Prefer `@dataclass(frozen=True)` or `NamedTuple` for simple value objects.
- Default to immutable data; avoid mutable default arguments.

## Code quality & formatting
- Follow PEP 8; keep imports grouped (stdlib, third-party, local) and ordered.
- Format with a formatter (e.g. `black`/`ruff format`) and lint with `ruff`/`flake8` + a type checker (`mypy`/`pyright`).
- Keep lines readable; prefer clarity over cleverness (DRY, but don't over-abstract).

## Testing
- Write tests for new behavior; structure them with class-based test cases.
- Cover edge cases and failure paths, not just the happy path.
