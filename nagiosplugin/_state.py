"""Enum-based replacement for the state objects in :mod:`nagiosplugin.state`.

:class:`State` is the new way to name check outcomes. During the
deprecation period of :mod:`nagiosplugin.state` both sets of objects exist
side by side: the legacy objects are left untouched, and the library keeps
handing them out unless the plugin opts in with :func:`use_state_enum`.

This module is private. :class:`State` and :func:`use_state_enum` are
exported from the :mod:`nagiosplugin` top-level name space.
"""

import enum
import warnings
from collections.abc import Callable, Iterable
from typing import Any, Self

from . import state as _legacy
from .state import ServiceState

_enum_active = False


def _deprecated_tuple_method(name: str) -> Callable[..., Any]:
    """Wrap tuple method `name` so that calling it on a State member warns."""

    def method(self: 'State', *args: Any) -> Any:
        warnings.warn(
            f'using State members as tuples ({name}) is deprecated, use the '
            'code and text attributes instead',
            DeprecationWarning, stacklevel=2)
        return getattr(tuple, name)(self, *args)

    return method


class State(ServiceState, enum.Enum):
    """The four check outcomes defined by the :term:`Nagios plugin API`.

    Members have the same :attr:`code` and :attr:`text` attributes as the
    legacy state objects, convert with :func:`str` and :func:`int` in the
    same way, and compare equal to (and order consistently with) their
    legacy counterparts. :attr:`value` is the exit code, so ``State(2)`` is
    ``State.Critical``.

    Members are currently also :class:`~nagiosplugin.state.ServiceState`
    tuples. This is a transitional implementation detail: indexing,
    unpacking or taking the length of a member is deprecated.
    """

    OK = (0, 'ok')
    Warning = (1, 'warning')
    Critical = (2, 'critical')
    Unknown = (3, 'unknown')

    def __new__(cls, code: int, text: str) -> Self:
        """Create a member whose enum value is its exit code."""
        obj = ServiceState.__new__(cls, code, text)
        obj._value_ = code
        return obj

    # Enum's own __repr__ would apply the mixin's (tuple) repr to the value.
    def __repr__(self) -> str:
        """Representation in the usual enum style."""
        return f'<{type(self).__name__}.{self.name}: {self.code}>'

    # Enum replaces __str__ and __format__ inherited from a mixin unless they
    # are defined in the class body.
    def __str__(self) -> str:
        """Plugin-API compliant text representation."""
        return self.text

    def __format__(self, format_spec: str) -> str:
        """Format the text representation."""
        return format(self.text, format_spec)

    __getitem__ = _deprecated_tuple_method('__getitem__')
    __iter__ = _deprecated_tuple_method('__iter__')
    __len__ = _deprecated_tuple_method('__len__')

    def __bool__(self) -> bool:
        """Members are always true, like the legacy state objects."""
        return True

    @classmethod
    def worst(cls, states: Iterable[ServiceState]) -> 'State':
        """Reduce `states` to the most significant state.

        Legacy state objects are accepted as well.

        :returns: :class:`State` member, :attr:`State.OK` if `states` is
            empty
        """
        # mypy reads the member signature (code, text), not lookup by value
        return cls(max((int(state) for state in states), default=0))  # type: ignore[call-arg]


class _LegacyStates:
    """The legacy state objects under the attribute names used by State."""

    OK = _legacy.Ok
    Warning = _legacy.Warn
    Critical = _legacy.Critical
    Unknown = _legacy.Unknown


def use_state_enum(enabled: bool = True) -> None:
    """Make the library create and return :class:`State` members.

    By default, states created by the library itself (for example in
    :meth:`ScalarContext.evaluate() <nagiosplugin.context.ScalarContext.evaluate>`
    or :attr:`Check.state <nagiosplugin.check.Check.state>`) are the legacy
    objects from :mod:`nagiosplugin.state`. After calling this function they
    are :class:`State` members instead, and legacy state objects passed to
    :class:`~nagiosplugin.result.Result` are converted to :class:`State`
    members.

    The setting is process-wide. Call this once, before creating any
    results, and use :class:`State` exclusively afterwards.

    :param enabled: pass `False` to switch back to the legacy objects
    """
    global _enum_active
    _enum_active = enabled


def active() -> type[State] | type[_LegacyStates]:
    """Return the name space of the states the library should create.

    Must be called when a state is needed, not at import time.
    """
    return State if _enum_active else _LegacyStates


def coerce(state: Any) -> Any:
    """Convert a legacy `state` to its :class:`State` member if opted in.

    Anything that has no :class:`State` counterpart is returned unchanged.
    """
    if not _enum_active or isinstance(state, State):
        return state
    if isinstance(state, ServiceState):
        try:
            return State(int(state))  # type: ignore[call-arg]
        except ValueError:
            pass
    return state
