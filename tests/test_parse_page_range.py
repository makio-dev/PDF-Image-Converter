"""parse_page_range のユニットテスト"""

import pytest

from main import parse_page_range


class TestParsePageRange:
    """正常系テスト"""

    def test_single_page(self):
        assert parse_page_range("1", 10) == [0]

    def test_multiple_pages(self):
        assert parse_page_range("1,3,5", 10) == [0, 2, 4]

    def test_page_range(self):
        assert parse_page_range("1-3", 10) == [0, 1, 2]

    def test_mixed(self):
        assert parse_page_range("1,3,5-7", 10) == [0, 2, 4, 5, 6]

    def test_with_spaces(self):
        assert parse_page_range(" 1 , 3 , 5 - 7 ", 10) == [0, 2, 4, 5, 6]

    def test_last_page(self):
        assert parse_page_range("10", 10) == [9]

    def test_full_range(self):
        assert parse_page_range("1-10", 10) == list(range(10))

    def test_single_page_range(self):
        """範囲指定で開始と終了が同じ"""
        assert parse_page_range("5-5", 10) == [4]

    def test_duplicates_removed(self):
        """重複ページは除去される"""
        assert parse_page_range("1,1,2,2", 10) == [0, 1]

    def test_overlapping_ranges(self):
        """重複する範囲は統合される"""
        assert parse_page_range("1-3,2-4", 10) == [0, 1, 2, 3]

    def test_unsorted_input(self):
        """入力順に関わらずソートされる"""
        assert parse_page_range("5,1,3", 10) == [0, 2, 4]

    def test_empty_parts_ignored(self):
        """末尾カンマなどの空パートは無視"""
        assert parse_page_range("1,2,", 10) == [0, 1]


class TestParsePageRangeErrors:
    """異常系テスト"""

    def test_page_zero(self):
        with pytest.raises(ValueError, match="ページ番号が範囲外"):
            parse_page_range("0", 10)

    def test_page_exceeds_total(self):
        with pytest.raises(ValueError, match="ページ番号が範囲外"):
            parse_page_range("11", 10)

    def test_range_exceeds_total(self):
        with pytest.raises(ValueError, match="ページ範囲が不正"):
            parse_page_range("5-11", 10)

    def test_reversed_range(self):
        with pytest.raises(ValueError, match="ページ範囲が不正"):
            parse_page_range("5-3", 10)

    def test_range_start_zero(self):
        with pytest.raises(ValueError, match="ページ範囲が不正"):
            parse_page_range("0-3", 10)

    def test_invalid_format(self):
        with pytest.raises(ValueError):
            parse_page_range("abc", 10)

    def test_invalid_range_format(self):
        with pytest.raises(ValueError, match="不正なページ範囲"):
            parse_page_range("1-2-3", 10)

    def test_negative_page(self):
        with pytest.raises(ValueError):
            parse_page_range("-1", 10)
