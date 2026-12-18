#
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.

from pathlib import Path

from buildstream import utils
from buildstream.downloadablefilesource import _download_file, _UrlOpenerCreator


def test_long_url_directory_name():
    # Existing mirror names at the filesystem limit must still be found.
    url = "src:/a.tar.gz#".ljust(255, "0")
    assert utils.url_directory_name(url) == "src__a_tar_gz_".ljust(255, "0")

    # Don't truncate the URL or hash its lossy normalized form.
    name = utils.url_directory_name(url + "?")
    assert len(name.encode("utf-8")) <= 255
    assert name != utils.url_directory_name(url + "-")
    assert name == utils.url_directory_name(url + "?")
    assert name != utils.url_directory_name(name)


def test_download_long_basename(tmp_path):
    archive = tmp_path / "a.tar.gz"
    archive.write_bytes(b"source data")
    url = archive.as_uri() + "#" + "0" * 256
    directory = tmp_path / "download"
    directory.mkdir()

    path, _, error = _download_file(_UrlOpenerCreator(None), url, None, str(directory), False)
    assert error is None
    assert Path(path).read_bytes() == archive.read_bytes()
