import eyed3
import pytest

from eyed3.id3.apple import PCST, PCST_FID, WFED, WFED_FID


@pytest.fixture
def episode(tmp_path, id3tag):
    path = tmp_path / "episode.id3"
    id3tag.title = "Episode"
    id3tag.save(str(path))
    return eyed3.load(path)


def test_add_and_update_feed(episode, eyeD3):
    plugin = ["-P", "itunes-podcast"]
    tag = eyeD3(episode, plugin + ["--add"]).tag
    assert PCST_FID in tag.frame_set
    assert tag.getTextFrame(WFED_FID) == "http://eyeD3.nicfit.net/"

    url = "https://example.org/feed.xml"
    tag = eyeD3(episode, plugin + ["--feed-url", url]).tag
    assert [frame.text for frame in tag.frame_set[WFED_FID]] == [url]
    assert eyeD3(episode, plugin + ["--add"]).tag.getTextFrame(WFED_FID) == url

    tag = eyeD3(episode, plugin + ["--remove"]).tag
    assert PCST_FID not in tag.frame_set
    assert WFED_FID not in tag.frame_set
    assert tag.title == "Episode"


def test_add_with_feed_url(episode, eyeD3):
    url = "https://example.org/podcast"
    plugin = ["-P", "itunes-podcast"]
    tag = eyeD3(episode, plugin + ["--add", "--feed-url", url]).tag
    assert PCST_FID in tag.frame_set
    assert tag.getTextFrame(WFED_FID) == url

    tag = eyeD3(episode, plugin + ["--remove", "--feed-url", url], expected_retval=2).tag
    assert PCST_FID in tag.frame_set
    assert tag.getTextFrame(WFED_FID) == url


def test_add_repairs_empty_feed(episode, eyeD3):
    episode.tag.frame_set[PCST_FID] = PCST()
    episode.tag.frame_set[WFED_FID] = WFED()
    episode.tag.save()
    assert eyed3.load(episode.path).tag.getTextFrame(WFED_FID) == ""

    tag = eyeD3(episode, ["-P", "itunes-podcast", "--add"]).tag
    assert PCST_FID in tag.frame_set
    assert [frame.text for frame in tag.frame_set[WFED_FID]] == ["http://eyeD3.nicfit.net/"]
