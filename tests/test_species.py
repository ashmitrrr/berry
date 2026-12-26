"""Species selection and the sprites shipped with berry."""

import pytest
from click.testing import CliRunner
from PIL import Image

from berry import state
from berry.cli import ASSETS_DIR, main
from berry.render import menubar_frame, mood_frames


def test_species_switch_preserves_pet(tmp_path, monkeypatch):
    monkeypatch.setattr(state, "STATE_DIR", tmp_path)
    monkeypatch.setattr(state, "STATE_FILE", tmp_path / "state.json")
    pet = state.PetState(name="pip", hunger=13, manual_sleep=True)
    state.save_state(pet)
    runner = CliRunner()
    for name in ("penguin", "cat"):
        result = runner.invoke(main, ["species", name])
        assert result.exit_code == 0, result.output
        assert name in result.output
        assert state.load_state().to_dict() == {**pet.to_dict(), "species": name}

    assert runner.invoke(main, ["species", "otter"]).exit_code == 2
    assert state.load_state() == pet


@pytest.mark.parametrize("mood", ["idle", "happy", "hungry", "sleeping", "alert", "running"])
def test_penguin_frames(mood):
    frames = mood_frames(ASSETS_DIR, "penguin", mood)
    assert len(frames) == 4
    for frame in frames:
        small = frame.with_name(f"{frame.stem}_menubar.png")
        for path, size in [(frame, 50), (small, 20), (menubar_frame(frame), 40)]:
            with Image.open(path) as image:
                assert image.size == (size, size)
                assert image.mode == "RGBA"
                assert image.getbbox() is not None
