import collections
import copy
import pickle
import unittest
import warnings

import nagiosplugin
from nagiosplugin import State, state
from nagiosplugin.state import ServiceState

PAIRS = [
    (State.OK, state.Ok),
    (State.Warning, state.Warn),
    (State.Critical, state.Critical),
    (State.Unknown, state.Unknown),
]


class Load(nagiosplugin.Resource):
    value = 0

    def probe(self):
        return nagiosplugin.Metric('load', self.value, context='load')


def run_check(value):
    """Run a check with warning range 2 and critical range 4 against `value`."""
    resource = Load()
    resource.value = value
    check = nagiosplugin.Check(resource, nagiosplugin.ScalarContext('load', '2', '4'))
    check()
    return check


class StateTest(unittest.TestCase):

    def test_member_names_follow_plugin_guidelines(self):
        self.assertEqual(['OK', 'Warning', 'Critical', 'Unknown'], [s.name for s in State])

    def test_str_and_format(self):
        self.assertEqual('warning', str(State.Warning))
        self.assertEqual('warning', f'{State.Warning}')
        self.assertEqual('  ok', f'{State.OK:>4}')

    def test_int(self):
        self.assertEqual(3, int(State.Unknown))

    def test_code_and_text(self):
        self.assertEqual((2, 'critical'), (State.Critical.code, State.Critical.text))

    def test_repr(self):
        self.assertEqual('<State.Warning: 1>', repr(State.Warning))

    def test_value_is_exit_code(self):
        self.assertEqual(1, State.Warning.value)
        self.assertIs(State.Warning, State(1))

    def test_ordering(self):
        self.assertTrue(State.OK < State.Warning < State.Critical < State.Unknown)

    def test_members_are_true(self):
        self.assertTrue(all(State))

    def test_pickle_and_copy_preserve_identity(self):
        for member in State:
            self.assertIs(member, pickle.loads(pickle.dumps(member)))
            self.assertIs(member, copy.deepcopy(member))

    def test_worst(self):
        self.assertIs(State.Critical, State.worst([State.OK, State.Critical, State.Warning]))

    def test_worst_of_emptyset_is_ok(self):
        self.assertIs(State.OK, State.worst([]))

    def test_worst_accepts_legacy_states(self):
        self.assertIs(State.Critical, State.worst([state.Ok, state.Critical, State.Warning]))

    def test_tuple_style_use_is_deprecated(self):
        for use in (lambda s: s[0], tuple, len):
            with self.assertWarns(DeprecationWarning):
                use(State.OK)

    def test_regular_use_does_not_warn(self):
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            for new, old in PAIRS:
                str(new), int(new), repr(new), hash(new), bool(new)
                self.assertEqual((new.code, new.text), (old.code, old.text))
            sorted([State.Unknown, state.Ok, State.Warning, state.Critical])


class LegacyInteropTest(unittest.TestCase):

    def test_equal_to_legacy_counterpart(self):
        for new, old in PAIRS:
            self.assertEqual(new, old)
            self.assertEqual(old, new)
            self.assertEqual(hash(new), hash(old))

    def test_not_equal_to_other_legacy_states(self):
        self.assertNotEqual(State.Warning, state.Critical)

    def test_ordering_across_apis(self):
        self.assertTrue(state.Ok < State.Warning < state.Critical < State.Unknown)

    def test_shares_dict_key_with_legacy_counterpart(self):
        by_state = collections.defaultdict(list)
        by_state[state.Warn].append('old')
        by_state[State.Warning].append('new')
        self.assertEqual({state.Warn: ['old', 'new']}, by_state)

    def test_members_are_service_states(self):
        self.assertIsInstance(State.OK, ServiceState)

    def test_legacy_states_are_not_enum_members(self):
        self.assertNotIsInstance(state.Ok, State)

    def test_results_compare_equal_across_apis(self):
        self.assertEqual(nagiosplugin.Result(state.Warn, 'hint'),
                         nagiosplugin.Result(State.Warning, 'hint'))

    def test_results_container_accepts_both_apis(self):
        results = nagiosplugin.Results(
            nagiosplugin.Result(state.Warn), nagiosplugin.Result(State.Critical),
            nagiosplugin.Result(State.OK), nagiosplugin.Result(state.Unknown))
        self.assertEqual([3, 2, 1, 0], [int(r.state) for r in results])
        self.assertEqual(state.Unknown, results.most_significant_state)


class LegacyDefaultTest(unittest.TestCase):
    """Without opting in, the library hands out the untouched legacy objects."""

    def test_legacy_objects_are_unchanged(self):
        self.assertIs(nagiosplugin.Ok, state.Ok)
        self.assertEqual('Warn', type(nagiosplugin.Warn).__name__)
        self.assertEqual("Ok(code=0, text='ok')", repr(nagiosplugin.Ok))

    def test_scalar_context_returns_legacy_states(self):
        for value, expected in ((1, state.Ok), (3, state.Warn), (5, state.Critical)):
            self.assertIs(expected, run_check(value).state)

    def test_empty_check_is_legacy_unknown(self):
        self.assertIs(state.Unknown, nagiosplugin.Check().state)

    def test_result_keeps_enum_state(self):
        self.assertIs(State.Warning, nagiosplugin.Result(State.Warning).state)

    def test_worst_returns_legacy_states(self):
        self.assertIs(state.Warn, state.worst([state.Ok, state.Warn]))
        self.assertIs(state.Ok, state.worst([]))


class EnumOptInTest(unittest.TestCase):

    def setUp(self):
        nagiosplugin.use_state_enum()
        self.addCleanup(nagiosplugin.use_state_enum, False)

    def test_scalar_context_returns_enum_states(self):
        for value, expected in ((1, State.OK), (3, State.Warning), (5, State.Critical)):
            self.assertIs(expected, run_check(value).state)

    def test_generic_context_returns_enum_ok(self):
        result = nagiosplugin.Context('ctx').evaluate(nagiosplugin.Metric('m', 1), None)
        self.assertIs(State.OK, result.state)

    def test_empty_check_is_enum_unknown(self):
        self.assertIs(State.Unknown, nagiosplugin.Check().state)

    def test_check_error_is_enum_unknown(self):
        class Broken(nagiosplugin.Resource):
            def probe(self):
                raise nagiosplugin.CheckError('problem')

        check = nagiosplugin.Check(Broken())
        check()
        self.assertIs(State.Unknown, check.results[0].state)

    def test_result_converts_legacy_states(self):
        for new, old in PAIRS:
            self.assertIs(new, nagiosplugin.Result(old).state)

    def test_result_keeps_custom_service_state(self):
        custom = ServiceState(4, 'custom')
        self.assertIs(custom, nagiosplugin.Result(custom).state)

    def test_bare_legacy_state_from_evaluate_is_converted(self):
        class LegacyContext(nagiosplugin.Context):
            def evaluate(self, metric, resource):
                return state.Warn

        check = nagiosplugin.Check(Load(), LegacyContext('load'))
        check()
        self.assertIs(State.Warning, check.state)

    def test_summary_treats_enum_ok_as_ok(self):
        self.assertEqual('load is 1', run_check(1).summary_str)

    def test_switching_back_restores_legacy_states(self):
        nagiosplugin.use_state_enum(False)
        self.assertIs(state.Unknown, nagiosplugin.Check().state)
        self.assertIs(state.Warn, nagiosplugin.Result(state.Warn).state)
