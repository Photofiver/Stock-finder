"""Offline RSI89-only SHORT signal and one-time risk reset tests."""
import unittest
from unittest.mock import Mock, patch
from decimal import Decimal
from types import SimpleNamespace
import blofin_live_hourly as live
import blofin_volume_flip_both_live as strategy


def candle_data(closes):
    result = []
    for i, close in enumerate(closes):
        opening = closes[i - 1] if i else close
        result.append({
            "ts": i * strategy.FIVE,
            "o": opening,
            "h": max(opening, close) + 0.01,
            "l": min(opening, close) - 0.01,
            "c": close,
            "v": 100 + i,
        })
    return result


class TestRsi89Btc15EntryGate(unittest.TestCase):
    close_ms = 100 * strategy.FIVE

    def market_rows(self, last, confirmation="1"):
        return [
            [str(self.close_ms - i * strategy.FIVE), "100", "110", "90",
             str(last if i == 1 else (100 if i == 4 else 103)),
             "1", "1", "1", confirmation if i == 1 else "1"]
            for i in range(1, 5)
        ]

    def test_positive_flat_negative_and_future(self):
        for price, allowed, reason in [(101, True, "PASS"), (100, True, "PASS"),
                                        (99, False, "BTC15_NEGATIVE")]:
            with self.subTest(price=price):
                future = [str(self.close_ms), "100", "110", "90",
                          "1", "1", "1", "1", "1"]
                api = Mock(return_value=[future] + self.market_rows(price))
                bot = SimpleNamespace(now_ms=lambda: self.close_ms + 30_000, market_get=api)
                result = strategy._rsi89_btc15_entry_gate(bot, self.close_ms)
                self.assertEqual((result["allowed"], result["reason"], result["return_pct"]),
                                 (allowed, reason, price - 100))
                api.assert_called_once_with("/api/v1/market/candles",
                    {"instId": "BTC-USDT", "bar": "5m", "limit": "8"})

    def test_missing_unconfirmed_duplicate_invalid_or_failed_data(self):
        good = self.market_rows(101)
        for data in [good[1:], self.market_rows(101, "0"), good + good[:1],
                     self.market_rows("NaN"), RuntimeError("unavailable")]:
            with self.subTest(data=data):
                api = (Mock(side_effect=data) if isinstance(data, Exception)
                       else Mock(return_value=data))
                bot = SimpleNamespace(now_ms=lambda: self.close_ms + 30_000, market_get=api)
                result = strategy._rsi89_btc15_entry_gate(bot, self.close_ms)
                self.assertFalse(result["allowed"])
                self.assertEqual(result["reason"], "BTC15_CONFIRMED_DATA_UNAVAILABLE")

    @patch.object(strategy, "RSI89_BTC15_ENTRY_GATE_ENABLED", True)
    def test_order_path_blocks_negative_missing_and_stale_gate(self):
        bot = SimpleNamespace(now_ms=lambda: self.close_ms + 30_000,
            SIGNAL_MAX_AGE_MS=120_000, get_tracked_positions=lambda s: {},
            get_open_positions=Mock(), risk_stop_active=lambda s: False)
        for gate, reason in [
            ({"allowed": False, "reason": "BTC15_NEGATIVE", "close_ms": self.close_ms},
             "BTC15_NEGATIVE"),
            (None, "BTC15_CONFIRMED_DATA_UNAVAILABLE"),
            ({"allowed": True, "reason": "PASS", "close_ms": self.close_ms - strategy.FIVE},
             "BTC15_CONFIRMED_DATA_UNAVAILABLE"),
        ]:
            with self.subTest(gate=gate):
                sig = {"side": "SHORT", "inst": "ABC-USDT", "rsi89_short_entry": True,
                       "signal_close_ms": self.close_ms, "btc15_entry_gate": gate}
                self.assertFalse(strategy._open_one(bot, {}, sig, {"ABC-USDT": {"ok": True}}))
                self.assertEqual(sig["preorder_rejection"], reason)
        bot.get_open_positions.assert_not_called()

    @patch.object(strategy, "RSI89_BTC15_ENTRY_GATE_ENABLED", True)
    def test_current_gate_allows_existing_broker_checks_to_run(self):
        broker = Mock(return_value=[{"instId": "UNTRACKED-USDT"}])
        bot = SimpleNamespace(now_ms=lambda: self.close_ms + 30_000,
            SIGNAL_MAX_AGE_MS=120_000, get_tracked_positions=lambda s: {},
            get_open_positions=broker, risk_stop_active=lambda s: False)
        sig = {"side": "SHORT", "inst": "ABC-USDT", "rsi89_short_entry": True,
               "signal_close_ms": self.close_ms, "btc15_entry_gate": {
                   "allowed": True, "reason": "PASS", "close_ms": self.close_ms}}
        self.assertFalse(strategy._open_one(bot, {}, sig, {"ABC-USDT": {"ok": True}}))
        self.assertNotIn("preorder_rejection", sig)
        broker.assert_called_once_with()


    def test_disabled_btc_gate_keeps_existing_broker_checks(self):
        self.assertFalse(strategy.RSI89_BTC15_ENTRY_GATE_ENABLED)
        for gate in (None, {"allowed": False, "reason": "BTC15_NEGATIVE",
                            "close_ms": self.close_ms}):
            with self.subTest(gate=gate):
                broker = Mock(return_value=[{"instId": "UNTRACKED-USDT"}])
                bot = SimpleNamespace(now_ms=lambda: self.close_ms + 30_000,
                    SIGNAL_MAX_AGE_MS=120_000, get_tracked_positions=lambda s: {},
                    get_open_positions=broker, risk_stop_active=lambda s: False)
                sig = {"side": "SHORT", "inst": "ABC-USDT",
                       "rsi89_short_entry": True, "signal_close_ms": self.close_ms,
                       "btc15_entry_gate": gate}
                self.assertFalse(strategy._open_one(bot, {}, sig, {"ABC-USDT": {"ok": True}}))
                self.assertNotIn("preorder_rejection", sig)
                broker.assert_called_once_with()


class TestShortRsi89(unittest.TestCase):
    def setUp(self):
        self.bot = SimpleNamespace(rsi_wilder=live.rsi_wilder)

    def test_fresh_rsi_cross_qualifies_short_without_volume_or_tunnel_gate(self):
        closes = [100 + i * 0.05 for i in range(70)] + [103.3, 104.3]
        bars = candle_data(closes)
        close_ms = len(bars) * strategy.FIVE
        sig = strategy.short_rsi89_signal(self.bot, bars, close_ms, 17, "TEST-USDT")
        self.assertIsNotNone(sig)
        self.assertEqual(sig["side"], "SHORT")
        self.assertTrue(sig["rsi89_short_entry"])
        self.assertLess(sig["rsi14_previous"], 89)
        self.assertGreater(sig["rsi14"], 89)
        # Remaining above 89 is not a fresh signal, even after closing the trade.
        more = candle_data(closes + [104.35])
        another = strategy.short_rsi89_signal(
            self.bot, more, len(more) * strategy.FIVE, 17, "TEST-USDT")
        self.assertIsNone(another)

    def test_already_above_89_is_not_eligible_without_upward_cross(self):
        bars = candle_data([100 + i * 0.05 for i in range(25)])
        bot = SimpleNamespace(rsi_wilder=lambda rows, period:
                              [None] * (len(rows)-2) + [90.1, 91.2])
        sig = strategy.short_rsi89_signal(
            bot, bars, len(bars) * strategy.FIVE, 1, "TEST-USDT")
        self.assertIsNone(sig)

    def test_no_cross_from_above_to_exactly_89_or_below(self):
        bars = candle_data([100 + i * 0.05 for i in range(25)])
        for last_rsi in (89.0, 88.99):
            bot = SimpleNamespace(rsi_wilder=lambda rows, period:
                                  [None] * (len(rows)-2) + [90.1, last_rsi])
            self.assertIsNone(strategy.short_rsi89_signal(
                bot, bars, len(bars) * strategy.FIVE, 1, "TEST-USDT"))

    def test_fresh_cross_boundary_and_rearm(self):
        bars = candle_data([100 + i * 0.05 for i in range(25)])
        for before, current, allowed in [(88.99, 89.0, True), (89.0, 90.0, False),
                                         (90.0, 88.5, False), (88.5, 91.0, True),
                                         (None, 95.0, False), (float("nan"), 91.0, False)]:
            with self.subTest(before=before, current=current):
                bot = SimpleNamespace(rsi_wilder=lambda rows, period:
                                      [None] * (len(rows)-2) + [before, current])
                sig = strategy.short_rsi89_signal(
                    bot, bars, len(bars) * strategy.FIVE, 1, "TEST-USDT")
                self.assertEqual(sig is not None, allowed)

    def test_same_cross_cannot_be_used_twice_after_close(self):
        close_ms = 100 * strategy.FIVE
        bot = SimpleNamespace(now_ms=lambda: close_ms + 30_000,
            SIGNAL_MAX_AGE_MS=120_000, get_tracked_positions=lambda s: {},
            get_open_positions=Mock(), risk_stop_active=lambda s: False)
        state = {"volume_long_order_attempts": {"TEST-USDT": {
            "signal_close_ms": close_ms, "status": "TRACKED"}}}
        sig = {"side": "SHORT", "inst": "TEST-USDT", "rsi89_short_entry": True,
               "signal_close_ms": close_ms}
        self.assertFalse(strategy._open_one(bot, state, sig, {}))
        self.assertEqual(sig["preorder_rejection"], "RSI89_SIGNAL_ALREADY_USED")
        bot.get_open_positions.assert_not_called()

    def test_never_use_unclosed_future_candle(self):
        closes = [100 + i * 0.05 for i in range(70)] + [103.3, 104.3]
        bars = candle_data(closes)
        prior_close = (len(bars) - 1) * strategy.FIVE
        self.assertIsNone(strategy.short_rsi89_signal(
            self.bot, bars, prior_close, 1, "TEST-USDT"))

    def test_reset_is_once_and_keeps_trade_history(self):
        saves = []
        bot = SimpleNamespace(
            MAX_NOTIONAL_USDT=Decimal("20"),
            clean_decimal=lambda v: format(v, "f"),
            now_ms=lambda: 123,
            save_state=lambda state: saves.append(dict(state)),
        )
        state = {
            "realized_pnl_usdt": "-3.5",
            "bankroll_pnl_baseline_usdt": "0",
            "risk_stop_triggered": True,
            "trades": {"total": 100},
            "trade_history": [1, 2],
        }
        strategy.reset_rsi89_risk_limit_once(bot, state)
        self.assertFalse(state["risk_stop_triggered"])
        self.assertEqual(state["bankroll_pnl_baseline_usdt"], "-3.5")
        self.assertEqual(state["bankroll_start_usdt"], "20")
        self.assertEqual(state["trade_history"], [1, 2])
        state["realized_pnl_usdt"] = "-4"
        strategy.reset_rsi89_risk_limit_once(bot, state)
        self.assertEqual(len(saves), 1)
        self.assertEqual(state["bankroll_pnl_baseline_usdt"], "-3.5")



class TestRsi89StopLoss71(unittest.TestCase):
    def setUp(self):
        self.detail = {
            "state": "live", "tpslId": "oco-123",
            "tpTriggerPrice": "97.5", "tpTriggerPriceType": "last",
            "slTriggerPrice": "0", "slTriggerPriceType": "",
        }
        self.posts = []
        self.saves = 0

        def private_request(method, path, params=None, body=None):
            if method == "GET" and path == "/api/v1/trade/order-tpsl-detail":
                return dict(self.detail)
            if method == "POST" and path == "/api/v1/trade/amend-tpsl":
                self.posts.append((path, dict(body)))
                if "newTpTriggerPrice" in body:
                    self.detail["tpTriggerPrice"] = body["newTpTriggerPrice"]
                    self.detail["tpTriggerPriceType"] = body["newTpTriggerPriceType"]
                if "newSlTriggerPrice" in body:
                    self.detail["slTriggerPrice"] = body["newSlTriggerPrice"]
                    self.detail["slTriggerPriceType"] = body["newSlTriggerPriceType"]
                return [{"code": "0", "tpslId": "oco-123"}]
            if method == "POST" and path == "/api/v1/trade/order-tpsl":
                self.posts.append((path, dict(body)))
                self.detail.update(
                    tpTriggerPrice=body["tpTriggerPrice"],
                    tpTriggerPriceType=body["tpTriggerPriceType"],
                    slTriggerPrice=body["slTriggerPrice"],
                    slTriggerPriceType=body["slTriggerPriceType"])
                return [{"code": "0", "tpslId": "oco-123"}]
            raise AssertionError((method, path))

        self.bot = SimpleNamespace(
            d=live.d, clean_decimal=live.clean_decimal, MARGIN_MODE="isolated",
            private_request=private_request, save_state=lambda _: None)
        self.pos = {
            "inst": "TEST-USDT", "side": "SHORT",
            "strategy": strategy.STRATEGY,
            "reference_entry": "100",
            "tp_sl_mode": strategy.RSI89_TP_ONLY_MODE,
            "tpsl_id": "oco-123",
        }
        self.meta = {"tickSize": "0.01"}

    def test_short_stop_loss_is_seven_point_one_percent_above_entry(self):
        self.assertEqual(
            strategy._protection_prices(self.bot, self.pos, self.meta),
            (Decimal("97.50"), Decimal("107.10")))

    def test_existing_tp_only_order_adds_stop_without_cancelling_tp(self):
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        path, body = self.posts[0]
        self.assertEqual(path, "/api/v1/trade/amend-tpsl")
        self.assertEqual(body["newSlTriggerPrice"], "107.1")
        self.assertEqual(body["newSlTriggerPriceType"], "last")
        self.assertEqual(self.detail["tpTriggerPrice"], "97.5")
        self.assertEqual(self.pos["sl_policy"], "SL7_1")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)

    def test_new_order_places_broker_tp_and_sl_together(self):
        self.pos.pop("tpsl_id")
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        path, body = self.posts[0]
        self.assertEqual(path, "/api/v1/trade/order-tpsl")
        self.assertEqual(body["tpTriggerPrice"], "97.5")
        self.assertEqual(body["slTriggerPrice"], "107.1")
        self.assertEqual(body["slTriggerPriceType"], "last")
        self.assertEqual(body["slOrderPrice"], "-1")
        self.assertEqual(self.pos["sl_policy"], "SL7_1")

    def test_existing_tp1_sl3_is_amended_to_tp2_5_sl71_on_same_broker_oco(self):
        self.pos.update(
            tp="99", sl="103",
            rsi89_tp_gross_pct="0.01", rsi89_sl_gross_pct="0.03")
        self.detail.update(
            tpTriggerPrice="99", slTriggerPrice="103", slTriggerPriceType="last")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        path, body = self.posts[0]
        self.assertEqual(path, "/api/v1/trade/amend-tpsl")
        self.assertEqual(body["tpslId"], "oco-123")
        self.assertEqual(body["newTpTriggerPrice"], "97.5")
        self.assertEqual(body["newSlTriggerPrice"], "107.1")
        self.assertEqual(self.detail["tpTriggerPrice"], "97.5")
        self.assertEqual(self.detail["slTriggerPrice"], "107.1")
        self.assertEqual(self.pos["rsi89_tp_gross_pct"], "0.025")
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.071")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)

    def test_existing_tp2_5_sl3_is_amended_to_sl71_on_same_broker_oco(self):
        self.pos.update(
            tp="97.5", sl="103",
            rsi89_tp_gross_pct="0.025", rsi89_sl_gross_pct="0.03")
        self.detail.update(
            tpTriggerPrice="97.5", slTriggerPrice="103", slTriggerPriceType="last")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        path, body = self.posts[0]
        self.assertEqual(path, "/api/v1/trade/amend-tpsl")
        self.assertEqual(body["tpslId"], "oco-123")
        self.assertEqual(body["newSlTriggerPrice"], "107.1")
        self.assertNotIn("newTpTriggerPrice", body)
        self.assertEqual(self.detail["tpTriggerPrice"], "97.5")
        self.assertEqual(self.detail["slTriggerPrice"], "107.1")
        self.assertEqual(self.pos["rsi89_tp_gross_pct"], "0.025")
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.071")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)

    def test_existing_sl6_is_amended_to_sl71_on_same_broker_oco(self):
        self.pos.update(
            tp="97.5", sl="106",
            rsi89_tp_gross_pct="0.025", rsi89_sl_gross_pct="0.06")
        self.detail.update(
            tpTriggerPrice="97.5", slTriggerPrice="106", slTriggerPriceType="last")
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        path, body = self.posts[0]
        self.assertEqual(path, "/api/v1/trade/amend-tpsl")
        self.assertEqual(body["tpslId"], "oco-123")
        self.assertEqual(body["newSlTriggerPrice"], "107.1")
        self.assertNotIn("newTpTriggerPrice", body)
        self.assertEqual(self.detail["slTriggerPrice"], "107.1")
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.071")
        self.assertEqual(self.pos["sl_policy"], "SL7_1")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)

    def test_existing_sl6_5_is_amended_to_sl7_1_on_same_broker_oco(self):
        self.pos.update(
            tp="97.5", sl="106.5",
            rsi89_tp_gross_pct="0.025", rsi89_sl_gross_pct="0.065")
        self.detail.update(
            tpTriggerPrice="97.5", slTriggerPrice="106.5", slTriggerPriceType="last")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        self.assertEqual(self.posts[0][0], "/api/v1/trade/amend-tpsl")
        self.assertEqual(self.posts[0][1]["newSlTriggerPrice"], "107.1")
        self.assertNotIn("newTpTriggerPrice", self.posts[0][1])
        self.assertEqual(self.detail["slTriggerPrice"], "107.1")
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.071")
        self.assertEqual(self.pos["sl_policy"], "SL7_1")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)

    def test_existing_sl9_is_amended_to_sl71_on_same_broker_oco(self):
        self.pos.update(
            tp="97.5", sl="109",
            rsi89_tp_gross_pct="0.025", rsi89_sl_gross_pct="0.09")
        self.detail.update(
            tpTriggerPrice="97.5", slTriggerPrice="109",
            tpTriggerPriceType="last", slTriggerPriceType="last")
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        self.assertEqual(self.posts[0][0], "/api/v1/trade/amend-tpsl")
        self.assertEqual(self.posts[0][1]["newSlTriggerPrice"], "107.1")
        self.assertNotIn("newTpTriggerPrice", self.posts[0][1])
        self.assertEqual(self.detail["slTriggerPrice"], "107.1")
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.071")
        self.assertEqual(self.pos["sl_policy"], "SL7_1")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")

    def test_rejected_sl6_to_sl71_keeps_existing_broker_sl6(self):
        self.pos.update(
            tp="97.5", sl="106",
            rsi89_tp_gross_pct="0.025", rsi89_sl_gross_pct="0.06")
        self.detail.update(
            tpTriggerPrice="97.5", slTriggerPrice="106", slTriggerPriceType="last")
        original_request = self.bot.private_request

        def rejects(method, path, params=None, body=None):
            if method == "POST" and path == "/api/v1/trade/amend-tpsl":
                return [{"code": "500", "msg": "not accepted"}]
            return original_request(method, path, params=params, body=body)

        self.bot.private_request = rejects
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(self.detail["slTriggerPrice"], "106")
        self.assertTrue(self.pos["trigger_migration_deferred"])
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.06")
        self.assertNotEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")

    def test_rejected_sl71_amend_preserves_sl3_and_defers_entries(self):
        self.pos.update(
            tp="97.5", sl="103",
            rsi89_tp_gross_pct="0.025", rsi89_sl_gross_pct="0.03")
        self.detail.update(
            tpTriggerPrice="97.5", slTriggerPrice="103", slTriggerPriceType="last")
        original_request = self.bot.private_request

        def rejects(method, path, params=None, body=None):
            if method == "POST" and path == "/api/v1/trade/amend-tpsl":
                return [{"code": "500", "msg": "not accepted"}]
            return original_request(method, path, params=params, body=body)

        self.bot.private_request = rejects
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(self.detail["slTriggerPrice"], "103")
        self.assertTrue(self.pos["trigger_migration_deferred"])
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.03")
        self.assertNotEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")

    def test_rejected_tp_2_5_preserves_old_oco_and_defers_entries(self):
        self.pos.update(
            tp="99", sl="103",
            rsi89_tp_gross_pct="0.01", rsi89_sl_gross_pct="0.03")
        self.detail.update(
            tpTriggerPrice="99", slTriggerPrice="103", slTriggerPriceType="last")
        original_request = self.bot.private_request

        def rejects(method, path, params=None, body=None):
            if method == "POST" and path == "/api/v1/trade/amend-tpsl":
                return [{"code": "500", "msg": "not accepted"}]
            return original_request(method, path, params=params, body=body)

        self.bot.private_request = rejects
        self.assertTrue(strategy._ensure_protection(self.bot, {}, self.pos, self.meta))
        self.assertEqual(self.detail["tpTriggerPrice"], "99")
        self.assertEqual(self.detail["slTriggerPrice"], "103")
        self.assertTrue(self.pos["trigger_migration_deferred"])
        self.assertEqual(self.pos["rsi89_tp_gross_pct"], "0.01")
        self.assertNotEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")

    def test_existing_sl8_is_amended_to_sl71_on_same_broker_oco(self):
        self.pos.update(
            sl="108", tp="99",
            rsi89_tp_gross_pct="0.01", rsi89_sl_gross_pct="0.08")
        self.detail.update(
            tpTriggerPrice="99", slTriggerPrice="108", slTriggerPriceType="last")
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)
        self.assertEqual(self.posts[0][0], "/api/v1/trade/amend-tpsl")
        self.assertEqual(self.posts[0][1]["tpslId"], "oco-123")
        self.assertEqual(self.posts[0][1]["newSlTriggerPrice"], "107.1")
        self.assertEqual(self.posts[0][1]["newTpTriggerPrice"], "97.5")
        self.assertEqual(self.detail["tpTriggerPrice"], "97.5")
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.071")
        self.assertEqual(self.pos["sl_policy"], "SL7_1")
        self.assertEqual(self.pos["protection_status"], "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(len(self.posts), 1)

    def test_broker_rejects_migration_keeps_existing_sl8_and_blocks_new_entries(self):
        self.pos.update(
            sl="108", tp="99",
            rsi89_tp_gross_pct="0.01", rsi89_sl_gross_pct="0.08")
        self.detail.update(
            tpTriggerPrice="99", slTriggerPrice="108", slTriggerPriceType="last")
        original_request = self.bot.private_request

        def rejects(method, path, params=None, body=None):
            if method == "POST" and path == "/api/v1/trade/amend-tpsl":
                return [{"code": "500", "msg": "not accepted"}]
            return original_request(method, path, params=params, body=body)

        self.bot.private_request = rejects
        self.assertTrue(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertEqual(self.detail["slTriggerPrice"], "108")
        self.assertTrue(self.pos["trigger_migration_deferred"])
        self.assertEqual(self.pos["rsi89_sl_gross_pct"], "0.08")
        self.assertNotEqual(self.pos["protection_status"],
                            "RSI89_TP2_5_SL7_1_LAST_ACTIVE")

    def test_unconfirmed_amend_never_claims_stop_loss_active(self):
        original_request = self.bot.private_request

        def rejects(method, path, params=None, body=None):
            if method == "POST" and path == "/api/v1/trade/amend-tpsl":
                return [{"code": "500", "msg": "not accepted"}]
            return original_request(method, path, params=params, body=body)

        self.bot.private_request = rejects
        self.assertFalse(strategy._ensure_protection(
            self.bot, {}, self.pos, self.meta))
        self.assertNotEqual(self.pos.get("protection_status"),
                            "RSI89_TP2_5_SL7_1_LAST_ACTIVE")
        self.assertEqual(self.detail["slTriggerPrice"], "0")


class TestCompoundedBankroll(unittest.TestCase):
    def test_initial_capital_uses_five_per_coin(self):
        self.assertEqual(
            strategy.compounded_position_target("20", "0", "20"),
            Decimal("5"))

    def test_realized_net_profit_is_reinvested(self):
        self.assertEqual(
            strategy.compounded_position_target("20.45", "0", "20.45"),
            Decimal("5.1125"))
        self.assertEqual(
            strategy.compounded_position_target("24", "0", "24"),
            Decimal("6"))

    def test_new_deposit_does_not_raise_budget(self):
        self.assertEqual(
            strategy.compounded_position_target("20", "0", "100"),
            Decimal("5"))

    def test_existing_exposure_and_cash_buffer_are_respected(self):
        self.assertEqual(
            strategy.compounded_position_target("20.45", "5.1125", "15.3375"),
            Decimal("5.1125"))
        self.assertEqual(
            strategy.compounded_position_target("20.45", "15.3375", "5.1125"),
            Decimal("0"))
        self.assertEqual(
            strategy.compounded_position_target("20.45", "0", "5.25"),
            Decimal("0"))

    def test_loss_never_unlocks_extra_leverage_or_capital(self):
        self.assertEqual(
            strategy.compounded_position_target("19.8", "0", "19.8"),
            Decimal("5"))
        self.assertEqual(
            strategy.compounded_position_target("4", "0", "100"),
            Decimal("0"))


class TestRsi89Targets71(unittest.TestCase):
    def setUp(self):
        self.bot = SimpleNamespace(d=live.d)
        self.meta = {"tickSize": "0.01"}

    def test_new_rsi89_short_has_tp2_5_and_sl71(self):
        pos = {"side": "SHORT", "reference_entry": "100",
               "tp_sl_mode": strategy.RSI89_TP_ONLY_MODE}
        self.assertEqual(strategy._protection_prices(self.bot, pos, self.meta),
                         (Decimal("97.50"), Decimal("107.10")))
        self.assertEqual(strategy._rsi89_policy_labels(self.bot, pos),
                         ("TP2_5", "SL7_1"))

    def test_legacy_open_rsi89_short_uses_requested_new_stop(self):
        pos = {"side": "SHORT", "reference_entry": "100",
               "tp_sl_mode": strategy.RSI89_TP_ONLY_MODE, "order_id": "old-live"}
        self.assertEqual(strategy._protection_prices(self.bot, pos, self.meta),
                         (Decimal("97.50"), Decimal("107.10")))
        self.assertEqual(strategy._rsi89_policy_labels(self.bot, pos),
                         ("TP2_5", "SL7_1"))

    def test_previous_tp143_sl525_position_keeps_broker_targets(self):
        pos = {"side": "SHORT", "reference_entry": "100",
               "tp_sl_mode": strategy.RSI89_TP_ONLY_MODE, "order_id": "new-live",
               "rsi89_tp_gross_pct": "0.0143", "rsi89_sl_gross_pct": "0.0525"}
        self.assertEqual(strategy._protection_prices(self.bot, pos, self.meta),
                         (Decimal("98.57"), Decimal("105.25")))
        self.assertEqual(strategy._rsi89_policy_labels(self.bot, pos),
                         ("TP1_43", "SL5_25"))

    def test_restored_target_uses_original_tick_alignment(self):
        pos = {"side": "SHORT", "reference_entry": "100.01",
               "tp_sl_mode": strategy.RSI89_TP_ONLY_MODE}
        tp, sl = strategy._protection_prices(self.bot, pos, self.meta)
        self.assertEqual((tp, sl), (Decimal("97.50"), Decimal("107.12")))


if __name__ == "__main__":
    unittest.main()
