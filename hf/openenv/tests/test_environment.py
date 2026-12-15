"""Run with the separately locked, actual official OpenEnv SDK installed."""

import unittest
from copy import deepcopy
from datetime import date
from importlib.metadata import PackageNotFoundError, distribution

from pelican_canvas_env._json_runtime import verify_json_runtime
from pelican_canvas_env.environment import PelicanCanvasEnvironment
from pelican_canvas_env.models import MAX_ACTIONS, MAX_ELEMENTS, MAX_EPISODES, CanvasAction
from pydantic import ValidationError

from pelicanbench.optional_runtime import verify_json_runtime as shared_runtime_guard


def add(name="wheel"):
    return CanvasAction(type="add", id=name, element={"tag": "circle", "attributes": {"r": 10}})


class CanvasEnvironmentTests(unittest.TestCase):
    def test_real_json_replacement_and_maintenance_boundary(self):
        self.assertIs(verify_json_runtime, shared_runtime_guard)
        with self.assertRaises(PackageNotFoundError):
            distribution("orjson")
        self.assertTrue(verify_json_runtime()["orjson_import_is_meteorjson"])
        with self.assertRaisesRegex(RuntimeError, "maintenance window expired"):
            verify_json_runtime(today=date(2027, 6, 1))

    def test_only_qualified_routes_are_exposed(self):
        from pelican_canvas_env.server import build_app

        bounded = build_app()
        paths = {route.path for route in bounded.app.router.routes}
        self.assertEqual(paths, {"/ws", "/health", "/schema"})

    def test_official_typed_environment_requires_reset(self):
        environment = PelicanCanvasEnvironment()
        result = environment.step(add())
        self.assertTrue(result.done)
        self.assertIn("reset", result.error)
        self.assertEqual(result.canvas.elements, {})

    def test_sessions_are_isolated_and_reset_is_deterministic(self):
        first, second = PelicanCanvasEnvironment(), PelicanCanvasEnvironment()
        one, two = first.reset(seed=7), second.reset(seed=7)
        self.assertEqual(one.canvas, two.canvas)
        first.step(add())
        self.assertEqual(second.state.element_count, 0)
        self.assertEqual(first.reset(seed=7).canvas, one.canvas)
        self.assertNotEqual(first.state.episode_id, second.state.episode_id)

    def test_invalid_action_preserves_canvas_and_consumes_attempt_budget(self):
        environment = PelicanCanvasEnvironment()
        environment.reset()
        environment.step(add())
        before = deepcopy(environment.canvas.canvas)
        result = environment.step(CanvasAction(type="group", ids=["wheel", "missing"], group="g"))
        self.assertIsNotNone(result.error)
        self.assertEqual(environment.canvas.canvas, before)
        self.assertEqual(result.action_attempts, 2)

    def test_episode_action_limit_prevents_any_later_mutation(self):
        environment = PelicanCanvasEnvironment()
        environment.reset()
        for _ in range(MAX_ACTIONS):
            result = environment.step(CanvasAction(type="delete", id="missing"))
        self.assertTrue(result.done)
        self.assertEqual(result.actions_remaining, 0)
        before = environment.state
        rejected = environment.step(add())
        self.assertIn("action limit", rejected.error)
        self.assertEqual(environment.state, before)

    def test_session_reset_limit_and_invalid_reset_preserve_state(self):
        environment = PelicanCanvasEnvironment()
        environment.reset()
        environment.step(add())
        before = environment.state
        with self.assertRaises(ValidationError):
            environment.reset(seed=True)
        self.assertEqual(environment.state, before)
        with self.assertRaises(ValidationError):
            environment.reset(unreviewed_option=True)
        for _ in range(MAX_EPISODES - 1):
            environment.reset()
        before = environment.state
        with self.assertRaisesRegex(ValueError, "episode limit"):
            environment.reset()
        self.assertEqual(environment.state, before)

    def test_element_budget_is_observed_without_forking_canvas_semantics(self):
        environment = PelicanCanvasEnvironment()
        environment.reset()
        for index in range(MAX_ELEMENTS):
            environment.step(add(f"e{index}"))
        before = environment.state.canvas_state_hash
        rejected = environment.step(add("overflow"))
        self.assertIn("element limit", rejected.error)
        self.assertEqual(environment.state.element_count, MAX_ELEMENTS)
        self.assertEqual(environment.state.canvas_state_hash, before)

    def test_action_types_and_content_are_bounded_before_execution(self):
        bad_values = [
            {"type": "unknown"},
            {"type": "add", "id": "wheel"},
            {"type": "undo", "id": "unexpected"},
            {"type": "group", "ids": ["same", "same"], "group": "g"},
            {"type": "group", "ids": [], "group": "g"},
            {"type": "checkpoint", "id": "x" * 65},
            {"type": "checkpoint", "id": "../../escape"},
            {"type": "undo", "metadata": {"unbounded": "data"}},
            {"type": "add", "id": "wheel", "element": {"tag": "script"}},
            {"type": "add", "id": "wheel", "element": {"tag": "circle", "attributes": {"r": True}}},
            {
                "type": "add",
                "id": "wheel",
                "element": {"tag": "circle", "attributes": {"r": float("inf")}},
            },
            {
                "type": "add",
                "id": "wheel",
                "element": {"tag": "path", "attributes": {"d": "x" * 257}},
            },
        ]
        for value in bad_values:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                CanvasAction.model_validate(value)

    def test_active_svg_values_use_the_existing_canvas_rejection(self):
        environment = PelicanCanvasEnvironment()
        environment.reset()
        result = environment.step(
            CanvasAction(
                type="add",
                id="x",
                element={
                    "tag": "circle",
                    "attributes": {"fill": "url(https://example.invalid/resource)"},
                },
            )
        )
        self.assertIn("active or external", result.error)
        self.assertEqual(result.canvas.elements, {})


if __name__ == "__main__":
    unittest.main()
