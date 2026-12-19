# SPDX-License-Identifier: MIT
"""Scoped user-authorized256MiB resource adapter, NOT a historical pin rewrite.

Only the per-member plain XML byte limit changes in this process. File-count,
complete total bytes, paths, UTF8/noDTD/entities, schema, rights/exclusions,
original source identity and scientific minima remain unchanged. Instrument the
previous compound guard BEFORE extraction to identify the exact next disjunct.
"""
from contextlib import contextmanager
from pathlib import Path
import re

from tools import v7_legal_prepare as p,v7_legal_transport as transport,v7_legal_python_archive as archive
from tools.protocol_common import sha256,write_json,_append_access_record
from spanver.v7_inputs import digest,valid_sha

LIMIT=256*1024**2
POLICY={'schema':'v7-wave7-legal-resource-amendment-v1','previous_XML_member_bytes':32*1024**2,
    'XML_member_maximum_bytes':LIMIT,'XML_file_count_maximum':400000,'complete_XML_total_bytes_maximum':16*1024**3,
    'mode':'bounded whole-member parse; archive extraction still streamed with per-member content SHA256 parity',
    'engineering_justification':'per-file in-memory protective limit is engineering, not a scientific source quota; explicit user permits256MiB; do not infer the old compound guard disjunct',
    'all_original_source_volumes_SHA256_must_match_authenticated_prior_native_observation':True,
    'source_rights_original_schema_UTF8_noDTD_entities_exclusions_and_scientific_minima_changed':False,
    'other_count_total_compressed_byte_limits_changed':False,'on_remaining_block':'terminal TECHNICAL FAIL, no subset/substitute or more limit increases'}
_ORIGINAL_MEMBERS=transport.archive_members


def inventory(listing):
    """Private exact offender inventory; original parser still validates syntax."""
    values=[];total=0;xml_count=0
    if not isinstance(listing,str) or len(listing)>160*1024**2:return {'diagnostic':'listing_type_or_byte_budget','entries':[]}
    for block in re.split(r'\r?\n\s*\r?\n',listing.strip()):
        fields={}
        for line in block.splitlines():
            if ' = ' in line:
                key,value=line.split(' = ',1);fields[key]=value
        name,size=fields.get('Path'),fields.get('Size')
        if not isinstance(name,str) or not isinstance(size,str) or not re.fullmatch(r'\d+',size):continue
        if fields.get('Folder')=='+' or fields.get('Attributes','').startswith('D') or not name.lower().endswith('.xml'):continue
        n=int(size);violations=[]
        if n<1:violations.append('XML_MEMBER_EMPTY')
        if n>LIMIT:violations.append('XML_MEMBER_BYTES_GT_256MiB')
        if xml_count>=p.MAX_XML_FILES:violations.append('XML_FILE_COUNT_GT_400000')
        total+=n
        if total>p.MAX_TOTAL_XML_BYTES:violations.append('COMPLETE_XML_TOTAL_BYTES_GT_16GiB')
        values.append({'path':name,'bytes':n,'preceding_XML_count':xml_count,'cumulative_XML_bytes':total,
                       'exceeds_previous_32MiB':n>32*1024**2,'violations':violations})
        xml_count+=1
    return {'schema':'v7-wave7-exact-legal-resource-inventory-v1','XML_files':xml_count,'complete_XML_bytes':total,
            'maximum_XML_member_bytes':max((v['bytes'] for v in values),default=0),
            'above_previous_32MiB':sum(v['exceeds_previous_32MiB'] for v in values),'entries':values}


@contextmanager
def resources(directory,expected_volumes):
    """Caller authenticates new CI scope; no payload access merely on import."""
    if (p.MAX_XML_BYTES!=32*1024**2 or p.MAX_XML_FILES!=400000 or p.MAX_TOTAL_XML_BYTES!=16*1024**3
            or set(expected_volumes)!={f'corpus_xml_lite.{x}' for x in ('z01','z02','z03','z04','zip')}
            or not all(valid_sha(v) for v in expected_volumes.values())):raise ValueError('original resource guards and exact five observed volume SHA256 values required')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    previous_cap,previous_members=p.MAX_XML_BYTES,transport.archive_members
    def checked(listing):
        observation=inventory(listing);write_json(directory/'native-exact-member-resource-inventory.json',observation)
        violations=[x for x in observation['entries'] if x['violations']]
        public={k:v for k,v in observation.items() if k!='entries'}
        public.update(policy=POLICY,exact_violation_class_counts={key:sum(key in x['violations'] for x in violations)
            for key in ('XML_MEMBER_EMPTY','XML_MEMBER_BYTES_GT_256MiB','XML_FILE_COUNT_GT_400000','COMPLETE_XML_TOTAL_BYTES_GT_16GiB')},
            first_offender_path_sha256=digest(violations[0]['path']) if violations else None,
            first_offender_bytes=violations[0]['bytes'] if violations else None)
        write_json(directory/'resource-guard-aggregate.json',public)
        _append_access_record(directory/'resource-amendment-journal.jsonl',{'phase':'BEFORE_original_member_guard_and_XML_extraction',
            'policy':POLICY,'native_inventory_sha256':sha256(directory/'native-exact-member-resource-inventory.json'),
            'original_source_bytes_mutated':False})
        return _ORIGINAL_MEMBERS(listing)
    p.MAX_XML_BYTES=LIMIT;transport.archive_members=checked
    try:yield lambda path: same_source_listing(path,expected_volumes,directory)
    finally:p.MAX_XML_BYTES=previous_cap;transport.archive_members=previous_members


def same_source_listing(path,expected_volumes,directory):
    actual={f.name:sha256(f) for f in archive.volume_paths(path)}
    _append_access_record(Path(directory)/'resource-amendment-journal.jsonl',{'phase':'authenticate_same_five_original_volume_bytes_BEFORE_archive_listing',
        'observed_volume_sha256':actual,'expected_from_authenticated_prior_run':expected_volumes,'matches':actual==expected_volumes})
    if actual!=expected_volumes:raise ValueError('original source SHA256 differs; no alternate corpus or extraction accepted')
    return archive.listing(path)
