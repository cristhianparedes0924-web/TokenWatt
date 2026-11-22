from unittest.mock import patch
import pytest

from tokenwatt.cli import main, parse_token_count


class TestCliTokenParsing:
    """Tests for token count argument shorthand parsing (20M, 500k, 1.5B)."""

    @pytest.mark.parametrize(
        "shorthand,expected",
        [
            ("20M", 20_000_000.0),
            ("20m", 20_000_000.0),
            ("500k", 500_000.0),
            ("500K", 500_000.0),
            ("1.5B", 1_500_000_000.0),
            ("1.5b", 1_500_000_000.0),
            ("1000", 1000.0),
            ("25000000", 25_000_000.0),
        ],
    )
    def test_parse_valid_token_shorthands(self, shorthand, expected):
        assert parse_token_count(shorthand) == pytest.approx(expected)

    @pytest.mark.parametrize("invalid", ["abc", "10X", "", "-5M"])
    def test_parse_invalid_token_shorthand_raises(self, invalid):
        with pytest.raises((ValueError, Exception)):
            parse_token_count(invalid)


class TestCliSubcommands:
    """Tests for CLI subcommands using temporary database."""

    def test_sync_offline(self, temp_db_path, capsys):
        # Run tokenwatt sync --offline --db <temp_db_path>
        ret = main(["sync", "--offline", "--db", temp_db_path])
        assert ret in (0, None)
        captured = capsys.readouterr()
        assert "offline" in captured.out.lower() or "sync" in captured.out.lower() or "ingested" in captured.out.lower()

    def test_models_search(self, temp_db_path, capsys):
        # Sync offline first, then search
        main(["sync", "--offline", "--db", temp_db_path])
        ret = main(["models", "--search", "llama", "--db", temp_db_path])
        assert ret in (0, None)
        captured = capsys.readouterr()
        assert "llama" in captured.out.lower()

    def test_compare_with_assumed_tps(self, temp_db_path, capsys):
        main(["sync", "--offline", "--db", temp_db_path])
        # Compare matching SPEC Example 2
        argv = [
            "compare",
            "--model", "meta-llama/llama-3.1-70b-instruct",
            "--tokens-in", "20M",
            "--tokens-out", "5M",
            "--tps", "580",
            "--utilization", "0.50",
            "--db", temp_db_path,
        ]
        ret = main(argv)
        assert ret in (0, None)
        captured = capsys.readouterr()
        out = captured.out.lower()
        # Verify exact status and provenance label
        assert "tokenwatt" in out
        assert "user assumption" in out, "CLI must explicitly label user-provided throughput as [USER ASSUMPTION]"

    def test_compare_missing_tps_when_no_benchmark(self, temp_db_path, capsys):
        main(["sync", "--offline", "--db", temp_db_path])
        # Compare a model on hardware without a benchmark (Tesla T4) and without --tps should exit with error
        argv = [
            "compare",
            "--model", "meta-llama/llama-3.1-8b-instruct",
            "--tokens-in", "4M",
            "--tokens-out", "1M",
            "--gpu", "Tesla T4",
            "--db", temp_db_path,
        ]
        exit_code = None
        try:
            exit_code = main(argv)
        except SystemExit as e:
            exit_code = e.code

        captured = capsys.readouterr()
        out = (captured.out + captured.err).lower()
        assert exit_code not in (0, None), f"Expected non-zero exit code when benchmark is missing, got {exit_code}"
        assert "no verified benchmark" in out
        assert "--tps" in out

    def test_breakeven_command(self, temp_db_path, capsys):
        main(["sync", "--offline", "--db", temp_db_path])
        argv = [
            "breakeven",
            "--model", "meta-llama/llama-3.1-70b-instruct",
            "--gpu", "A100 SXM4",
            "--gpus", "2",
            "--prompt-ratio", "0.80",
            "--tps", "580",
            "--db", temp_db_path,
        ]
        ret = main(argv)
        assert ret in (0, None)
        captured = capsys.readouterr()
        out = captured.out.lower()
        assert "break-even" in out or "breakeven" in out or "volume" in out
