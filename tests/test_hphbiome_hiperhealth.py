from __future__ import annotations

import importlib
import sys
import types

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import pytest

from hphbiome import (
    CuratedKnowledgeRecord,
    KnowledgeCollection,
    ScientificReference,
)


class FakeStage(str, Enum):
    DIAGNOSIS = 'diagnosis'
    TREATMENT = 'treatment'
    SCREENING = 'screening'


@dataclass(frozen=True)
class FakeSkillMetadata:
    name: str
    version: str = '0.1.0'
    stages: tuple[str, ...] = ()
    description: str = ''


@dataclass
class FakeInquiry:
    skill_name: str
    stage: str
    field: str
    label: str
    description: str = ''
    priority: str = 'supplementary'
    input_type: str = 'text'
    choices: list[str] | None = None


class FakeBaseSkill:
    def __init__(self, metadata: FakeSkillMetadata) -> None:
        self.metadata = metadata


@dataclass
class FakePipelineContext:
    patient: dict[str, Any] = field(default_factory=dict)
    results: dict[str, Any] = field(default_factory=dict)
    extras: dict[str, Any] = field(default_factory=dict)
    session_id: str | None = None


def install_fake_hiperhealth() -> None:
    pipeline = types.ModuleType('hiperhealth.pipeline')
    pipeline.BaseSkill = FakeBaseSkill
    pipeline.Inquiry = FakeInquiry
    pipeline.SkillMetadata = FakeSkillMetadata
    pipeline.Stage = FakeStage

    context = types.ModuleType('hiperhealth.pipeline.context')
    context.PipelineContext = FakePipelineContext

    hiperhealth = types.ModuleType('hiperhealth')
    hiperhealth.pipeline = pipeline

    sys.modules['hiperhealth'] = hiperhealth
    sys.modules['hiperhealth.pipeline'] = pipeline
    sys.modules['hiperhealth.pipeline.context'] = context


def import_skill_module() -> types.ModuleType:
    install_fake_hiperhealth()
    sys.modules.pop('hphbiome_hiperhealth', None)
    sys.modules.pop('hphbiome_hiperhealth.skill', None)
    return importlib.import_module('hphbiome_hiperhealth.skill')


def make_knowledge_collection() -> KnowledgeCollection:
    reference = ScientificReference(
        title='Fictional source alpha',
        authors=['Example Author Alpha'],
        source='Imaginary Research Review',
        identifier='fictional-id:alpha',
        canonical_url='https://example.test/sources/alpha',
    )
    return KnowledgeCollection(
        records=[
            CuratedKnowledgeRecord(
                id='fictional-record-reviewed-first',
                title='Amber fictional title',
                synthesis='First fictional amber synthesis.',
                references=[reference.identifier],
                review_status='fictional-reviewed',
            ),
            CuratedKnowledgeRecord(
                id='fictional-record-reviewed-second',
                title='Second fictional amber title',
                synthesis='Second fictional synthesis.',
                references=[reference.canonical_url],
                review_status='fictional-reviewed',
            ),
            CuratedKnowledgeRecord(
                id='fictional-record-draft',
                title='Draft fictional amber title',
                synthesis='Draft fictional synthesis.',
                references=[reference.identifier],
                review_status='fictional-draft',
            ),
        ],
        references=[reference],
    )


def test_skill_metadata_and_requirement_inquiries() -> None:
    module = import_skill_module()
    skill = module.HPHBiomeSkill()
    ctx = FakePipelineContext(patient={'symptoms': 'bloating'})

    inquiries = skill.check_requirements(FakeStage.DIAGNOSIS, ctx)

    assert skill.metadata.name == 'hphbiome'
    assert FakeStage.DIAGNOSIS in skill.metadata.stages
    assert {inquiry.field for inquiry in inquiries} >= {
        'dietary_history',
        'stool_pattern',
    }
    assert all(inquiry.priority == 'supplementary' for inquiry in inquiries)
    assert skill.check_requirements(FakeStage.TREATMENT, ctx) == []


def test_skill_injects_prompt_fragments_and_results() -> None:
    module = import_skill_module()
    skill = module.HPHBiomeSkill()
    ctx = FakePipelineContext(patient={'symptoms': 'bloating'})

    ctx = skill.pre(FakeStage.DIAGNOSIS, ctx)
    ctx = skill.execute(FakeStage.DIAGNOSIS, ctx)

    assert 'clinician judgment' in ctx.extras['prompt_fragments']['diagnosis']
    assert 'diet' in ctx.extras['prompt_fragments']['diagnosis_requirements']
    assert ctx.results['diagnosis']['hphbiome']['available_fields'] == {
        'symptoms': 'bloating'
    }


def test_package_lazy_exports_skill_and_version_fallback(monkeypatch) -> None:
    install_fake_hiperhealth()
    sys.modules.pop('hphbiome_hiperhealth', None)
    package = importlib.import_module('hphbiome_hiperhealth')

    def raise_not_found(_: str) -> str:
        raise package.PackageNotFoundError

    monkeypatch.setattr(package, 'version', raise_not_found)

    assert package.HPHBiomeSkill.__name__ == 'HPHBiomeSkill'
    assert package._version() == '0.1.0'

    try:
        package.not_available
    except AttributeError as exc:
        assert str(exc) == 'not_available'
    else:
        raise AssertionError('Expected AttributeError')


def test_skill_ignores_unregistered_stage_and_appends_fragment() -> None:
    module = import_skill_module()
    skill = module.HPHBiomeSkill()
    ctx = FakePipelineContext(
        patient={'symptoms': 'bloating'},
        extras={'prompt_fragments': {'treatment': 'Existing fragment.'}},
    )

    unchanged = skill.pre(FakeStage.SCREENING, ctx)
    unchanged = skill.execute(FakeStage.SCREENING, unchanged)
    changed = skill.pre(FakeStage.TREATMENT, unchanged)
    changed = skill.execute(FakeStage.TREATMENT, changed)

    assert changed.extras['prompt_fragments']['treatment'].startswith(
        'Existing fragment.\n\nConsider gut microbiome'
    )
    assert 'screening' not in changed.results
    assert 'hphbiome' in changed.results['treatment']


def test_skill_rejects_invalid_configured_collection() -> None:
    module = import_skill_module()

    with pytest.raises(
        TypeError,
        match=r'^collection must be a KnowledgeCollection$',
    ):
        module.HPHBiomeSkill(collection='not-a-collection')


def test_explicit_query_without_configured_collection_preserves_behavior() -> (
    None
):
    module = import_skill_module()
    skill = module.HPHBiomeSkill()
    ctx = FakePipelineContext(
        patient={'symptoms': 'fictional symptom'},
        extras={
            '_run_kwargs': {
                'hphbiome_query': 'amber',
                'hphbiome_allowed_review_statuses': ['fictional-reviewed'],
            }
        },
    )

    result = skill.execute(FakeStage.DIAGNOSIS, ctx)

    assert result.results['diagnosis']['hphbiome'] == {
        'available_fields': {'symptoms': 'fictional symptom'},
        'missing_recommended_fields': [
            'dietary_history',
            'stool_pattern',
            'recent_antibiotics',
            'medications',
            'allergies',
        ],
    }


@pytest.mark.parametrize(
    'run_kwargs',
    [
        {},
        'not-run-kwargs',
        {'hphbiome_query': 'amber'},
        {
            'hphbiome_allowed_review_statuses': ['fictional-reviewed'],
        },
    ],
    ids=['no-options', 'invalid-container', 'query-only', 'status-only'],
)
def test_configured_collection_requires_query_and_status_allowlist(
    run_kwargs: object,
) -> None:
    module = import_skill_module()
    skill = module.HPHBiomeSkill(collection=make_knowledge_collection())
    ctx = FakePipelineContext(extras={'_run_kwargs': run_kwargs})

    result = skill.execute(FakeStage.DIAGNOSIS, ctx)

    assert 'curated_knowledge' not in result.results['diagnosis']['hphbiome']


@pytest.mark.parametrize(
    'stage',
    [FakeStage.DIAGNOSIS, FakeStage.TREATMENT],
)
def test_explicit_query_exposes_limited_traceable_knowledge(
    stage: FakeStage,
) -> None:
    module = import_skill_module()
    skill = module.HPHBiomeSkill(collection=make_knowledge_collection())
    ctx = FakePipelineContext(
        patient={'symptoms': 'fictional symptom'},
        extras={
            '_run_kwargs': {
                'hphbiome_query': 'amber',
                'hphbiome_allowed_review_statuses': ['fictional-reviewed'],
                'hphbiome_limit': 1,
            }
        },
    )

    result = skill.execute(stage, ctx)
    biome_result = result.results[stage.value]['hphbiome']
    knowledge = biome_result['curated_knowledge']

    assert biome_result['available_fields'] == {
        'symptoms': 'fictional symptom'
    }
    assert len(knowledge['results']) == 1
    assert knowledge['results'][0]['record']['id'] == (
        'fictional-record-reviewed-first'
    )
    assert knowledge['results'][0]['record']['review_status'] == (
        'fictional-reviewed'
    )
    assert knowledge['results'][0]['references'][0]['identifier'] == (
        'fictional-id:alpha'
    )
    assert knowledge['results'][0]['references'][0]['canonical_url'] == (
        'https://example.test/sources/alpha'
    )
    assert knowledge['structured_context'] == {
        'results': [
            {
                'record_id': 'fictional-record-reviewed-first',
                'title': 'Amber fictional title',
                'synthesis': 'First fictional amber synthesis.',
                'review_status': 'fictional-reviewed',
                'score': 1.0,
                'references': [
                    {
                        'identifier': 'fictional-id:alpha',
                        'canonical_url': (
                            'https://example.test/sources/alpha'
                        ),
                    }
                ],
            }
        ]
    }
    assert 'First fictional amber synthesis.' in knowledge['text_context']
    assert 'fictional-id:alpha' in knowledge['text_context']
    assert 'https://example.test/sources/alpha' in (knowledge['text_context'])
    assert 'fictional-record-draft' not in str(knowledge)
    assert 'fictional-record-reviewed-second' not in str(knowledge)


def test_explicit_empty_status_allowlist_exposes_empty_context() -> None:
    module = import_skill_module()
    skill = module.HPHBiomeSkill(collection=make_knowledge_collection())
    ctx = FakePipelineContext(
        extras={
            '_run_kwargs': {
                'hphbiome_query': 'amber',
                'hphbiome_allowed_review_statuses': [],
            }
        }
    )

    result = skill.execute(FakeStage.DIAGNOSIS, ctx)
    knowledge = result.results['diagnosis']['hphbiome']['curated_knowledge']

    assert knowledge == {
        'results': [],
        'structured_context': {'results': []},
        'text_context': '',
    }
