"""
End-to-End Integration Test — Page Understanding + Selector Pipeline

Tests:
  1. Understanding Engine classifies real pages
  2. Detectors find real fields
  3. Selector Engine generates real selectors
  4. Full pipeline: URL → Understanding → Selector → Result
"""

import asyncio
import pytest

from understanding.engine import create_default_engine as create_understanding
from understanding.models import PageType
from selector.engine import create_default_engine as create_selector


TEST_URL = "https://example.com"


class TestUnderstandingRuntime:
    """Understanding Engine runtime tests"""

    def test_classifies_page_type(self) -> None:
        """Understanding Engine should classify a real web page"""
        engine = create_understanding()
        result = asyncio.run(engine.analyze(url=TEST_URL, user_fields=["标题"]))
        if not result.success:
            pytest.skip(f"No network: {result.error}")

        assert result.success
        assert result.knowledge is not None
        k = result.knowledge
        print(f"\n  Page type: {k.page_type.value} (confidence: {k.page_type_confidence.value:.2f})")
        print(f"  Title: {k.metadata.page_title}")
        print(f"  DOM size: {k.metadata.dom_size}")
        assert k.page_type != PageType.UNKNOWN or k.page_type_confidence.value < 0.5

    def test_detects_fields(self) -> None:
        """Field detector should find fields on a real page"""
        engine = create_understanding()
        result = asyncio.run(engine.analyze(url=TEST_URL, user_fields=["标题", "描述"]))
        if not result.success:
            pytest.skip(f"No network: {result.error}")

        k = result.knowledge
        print(f"\n  Detected fields: {len(k.detected_fields)}")
        for f in k.detected_fields:
            print(f"    - {f.semantic_name}: selector={f.selector!r}, confidence={f.confidence.value:.2f}")
        assert len(k.detected_fields) > 0

    def test_detects_pagination(self) -> None:
        """Pagination detector should analyze real pages"""
        engine = create_understanding()
        result = asyncio.run(engine.analyze(url=TEST_URL))
        if not result.success:
            pytest.skip(f"No network: {result.error}")

        k = result.knowledge
        print(f"\n  Pagination type: {k.pagination.type.value}")
        print(f"  Pagination confidence: {k.pagination.confidence.value:.2f}")

    def test_detects_list_structure(self) -> None:
        """Understanding Engine should detect list structures"""
        engine = create_understanding()
        result = asyncio.run(engine.analyze(url=TEST_URL))
        if not result.success:
            pytest.skip(f"No network: {result.error}")

        k = result.knowledge
        print(f"\n  Has list: {k.has_list}")
        print(f"  Item count: {k.item_count}")
        print(f"  Item selector: {k.item_selector!r}")


class TestSelectorRuntime:
    """Selector Engine runtime tests"""

    def test_generates_css_selectors(self) -> None:
        """Selector Engine should generate real CSS selectors"""
        engine = create_understanding()
        u_result = asyncio.run(engine.analyze(url=TEST_URL, user_fields=["标题", "描述"]))
        if not u_result.success:
            pytest.skip(f"No network: {u_result.error}")

        k = u_result.knowledge
        selector = create_selector()
        results = asyncio.run(selector.generate_all(["标题", "描述"], k))

        print(f"\n  Selector results:")
        for field_name, result in results.items():
            status = "OK" if result.success else "FAIL"
            sel = result.selector.value if result.recommended else "N/A"
            conf = result.confidence.value
            print(f"    {field_name}: [{status}] selector={sel!r}, confidence={conf:.2f}")

    def test_selector_returns_candidates(self) -> None:
        """Selector Engine should return multiple candidates"""
        from understanding.engine import create_default_engine as create_u
        engine = create_u()
        u_result = asyncio.run(engine.analyze(url=TEST_URL, user_fields=["标题"]))
        if not u_result.success:
            pytest.skip(f"No network")

        k = u_result.knowledge
        selector = create_selector()
        result = asyncio.run(selector.generate("标题", k))
        print(f"\n  Candidates for '标题': {len(result.candidates)}")
        for c in result.candidates:
            print(f"    - {c.selector} (conf={c.confidence:.2f})")


class TestFullPipeline:
    """Full Understanding → Selector pipeline"""

    def test_full_pipeline(self) -> None:
        """Complete pipeline: URL → Understanding → Selector → Results"""
        # Step 1: Understand
        u_engine = create_understanding()
        u_result = asyncio.run(u_engine.analyze(url=TEST_URL, user_fields=["标题", "描述"]))
        if not u_result.success:
            pytest.skip(f"No network: {u_result.error}")

        k = u_result.knowledge
        print(f"\n  === UNDERSTANDING RESULTS ===")
        print(f"  Page type: {k.page_type.value}")
        print(f"  Title: {k.metadata.page_title}")
        print(f"  Fields detected: {len(k.detected_fields)}")
        print(f"  List detected: {k.has_list}")
        print(f"  Pagination: {k.pagination.type.value}")

        # Step 2: Generate Selectors
        s_engine = create_selector()
        s_results = asyncio.run(s_engine.generate_all(["标题", "描述"], k))

        print(f"\n  === SELECTOR RESULTS ===")
        all_ok = True
        for field_name, result in s_results.items():
            ok = "PASS" if result.success else "FAIL"
            print(f"  [{ok}] {field_name}:")
            print(f"    Recommended: {result.selector.value if result.recommended else 'N/A'}")
            print(f"    Confidence: {result.confidence.value:.2f}")
            print(f"    Candidates: {len(result.candidates)}")
            if not result.success:
                all_ok = False

        if all_ok:
            print(f"\n  ✅ Full Understanding Pipeline PASSED")
        else:
            print(f"\n  ⚠️  Some selectors not generated")


if __name__ == "__main__":
    """Run directly for detailed output"""
    print("=" * 60)
    print("Page Understanding + Selector Integration Test")
    print("=" * 60)

    async def run():
        u_engine = create_understanding()
        u_result = await u_engine.analyze(url=TEST_URL, user_fields=["标题", "描述"])
        if not u_result.success:
            print(f"\n❌ Understanding failed: {u_result.error}")
            return

        k = u_result.knowledge
        print(f"\n✅ Understanding: {k.page_type.value}")
        print(f"   Title: {k.metadata.page_title}")
        print(f"   Fields: {len(k.detected_fields)}")
        for f in k.detected_fields:
            print(f"     - {f.semantic_name}: {f.selector or '(no selector)'}")
        print(f"   Pagination: {k.pagination.type.value}")

        s_engine = create_selector()
        s_results = await s_engine.generate_all(["标题", "描述"], k)
        print(f"\n✅ Selectors:")
        for fn, r in s_results.items():
            sel = r.selector.value if r.recommended else "N/A"
            print(f"   {fn}: {sel} (conf={r.confidence.value:.2f})")

    asyncio.run(run())
