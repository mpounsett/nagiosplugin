.. _deprecations:

Deprecations
============

Deprecation Policy
------------------

An interface that is going to be removed from nagiosplugin is deprecated first.
A deprecated interface keeps working, but emits a :exc:`DeprecationWarning`
when it is used and is listed in the table below.

A deprecated interface MUST NOT be removed until both of the following are
true:

* at least 12 months have passed since the release that deprecated it, and
* at least one minor version has been released since the release that
  deprecated it.

Both conditions set the earliest point at which a removal is allowed, not a
schedule. An interface MAY remain available for longer than that.

Deprecations and removals are also recorded in the :doc:`changelog
</history>`.

Deprecated Interfaces
---------------------

.. list-table::
   :header-rows: 1

   * - Interface
     - Deprecated in
     - Removed no earlier than
     - Replacement
     - Tracking issue
   * - ``nagiosplugin.compat``
     - 1.5.0
     - 12 months after the 1.5.0 release, and 1.6.0
     - Use the Python standard library directly.
     - `#142 <https://github.com/mpounsett/nagiosplugin/issues/142>`_
   * - :class:`~nagiosplugin.result.ScalarResult`
     - 1.2.2
     - 12 months after the 1.5.0 release, and 1.6.0
     - Use :class:`~nagiosplugin.result.Result`.
     - `#170 <https://github.com/mpounsett/nagiosplugin/issues/170>`_

Removed Interfaces
------------------

.. list-table::
   :header-rows: 1

   * - Interface
     - Deprecated in
     - Removed in
     - Tracking issue
   * - None yet
     -
     -
     -


.. vim: set spell spelllang=en:
