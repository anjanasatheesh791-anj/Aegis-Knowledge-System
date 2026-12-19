
import json
from pathlib import Path

from .ikr_schema import create_fact


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "diagram_facts.jsonl"
)


def build_diagram_facts():
    """
    Create manually verified relationships from:
    1. Hydraulic schematic AEG-DWG-H01
    2. Wiring diagram AEG-DWG-W03

    These relationships were interpreted manually from
    the original diagrams, not automatically extracted.
    """

    relationships = [
        # -----------------------------------------
        # HYDRAULIC SCHEMATIC: AEG-DWG-H01
        # -----------------------------------------

        {
            "entity_id": "PS-04A",
            "attribute": "control_signal_connection",
            "value": "PLC-03",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible purple connection between PS-04A "
                "and PLC-03; legend identifies purple lines "
                "as control/signal connections."
            ),
        },
        {
            "entity_id": "PLC-03",
            "attribute": "control_signal_connection",
            "value": "IV-21",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible purple connection between PLC-03 "
                "and IV-21; legend identifies purple lines "
                "as control/signal connections."
            ),
        },
        {
            "entity_id": "PS-04A",
            "attribute": "hydraulic_connection",
            "value": "Hydraulic Power Unit (HPU)",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible grey line between PS-04A and HPU; "
                "legend identifies grey lines as hydraulic "
                "fluid paths."
            ),
        },
        {
            "entity_id": "HPU",
            "attribute": "hydraulic_connection",
            "value": "Main Reservoir",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible grey line between HPU and Main "
                "Reservoir; legend identifies grey lines "
                "as hydraulic fluid paths."
            ),
        },
        {
            "entity_id": "Main Reservoir",
            "attribute": "hydraulic_connection",
            "value": "Press Circuit",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible grey line between Main Reservoir "
                "and Press Circuit; legend identifies grey "
                "lines as hydraulic fluid paths."
            ),
        },
        {
            "entity_id": "IV-21",
            "attribute": "hydraulic_connection",
            "value": "Press Circuit",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible grey line between IV-21 and Press "
                "Circuit; legend identifies grey lines as "
                "hydraulic fluid paths."
            ),
        },
        {
            "entity_id": "Main Reservoir",
            "attribute": "reservoir_interconnect",
            "value": "Auxiliary Reservoir",
            "source_file": "system_diagram_hydraulic.pdf",
            "evidence_text": (
                "Visible tan line between Main Reservoir "
                "and Auxiliary Reservoir; legend identifies "
                "tan lines as reservoir interconnects."
            ),
        },

        # -----------------------------------------
        # WIRING DIAGRAM: AEG-DWG-W03
        # -----------------------------------------

        {
            "entity_id": "PLC-03",
            "attribute": "wiring_connection",
            "value": "TB-7",
            "source_file": "wiring_diagram.pdf",
            "evidence_text": (
                "Visible wiring line between PLC-03 "
                "and Terminal Block TB-7."
            ),
        },
        {
            "entity_id": "TB-7",
            "attribute": "wiring_connection",
            "value": "J-14",
            "source_file": "wiring_diagram.pdf",
            "evidence_text": (
                "Visible wiring line between Terminal "
                "Block TB-7 and Connector J-14."
            ),
        },
        {
            "entity_id": "TB-7",
            "attribute": "wiring_connection",
            "value": "J-15",
            "source_file": "wiring_diagram.pdf",
            "evidence_text": (
                "Visible wiring line between Terminal "
                "Block TB-7 and Connector J-15."
            ),
        },
        {
            "entity_id": "J-14",
            "attribute": "connected_field_device",
            "value": "Pressure transducer",
            "source_file": "wiring_diagram.pdf",
            "evidence_text": (
                "Visible connection between Connector "
                "J-14 and the PRESSURE XDCR field device."
            ),
        },
        {
            "entity_id": "J-15",
            "attribute": "connected_field_device",
            "value": "IV-21 solenoid",
            "source_file": "wiring_diagram.pdf",
            "evidence_text": (
                "Visible connection between Connector "
                "J-15 and the IV-21 SOLENOID."
            ),
        },
        {
            "entity_id": "J-14/TB-7",
            "attribute": "identified_field_device",
            "value": "PS-04A",
            "source_file": "wiring_diagram.pdf",
            "evidence_text": (
                "Drawing note explicitly identifies the "
                "field device wired at Connector J-14 / "
                "Terminal Block TB-7 as the HPU discharge "
                "pressure transducer described elsewhere "
                "as PS-04A."
            ),
        },
    ]

    facts = []

    for number, relationship in enumerate(relationships, start=532):
        fact = create_fact(
            fact_id=f"F{number:05d}",
            entity_id=relationship["entity_id"],
            attribute=relationship["attribute"],
            value=relationship["value"],
            source_file=relationship["source_file"],
            source_location={"page_number": 1},
            source_type="pdf",
            document_revision=None,
            effective_date=None,
            extraction_method="manual",
            confidence=None,
            conflict_status="unchecked",
            evidence_text=relationship["evidence_text"],
        )

        facts.append(fact)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for fact in facts:
            file.write(json.dumps(fact, ensure_ascii=False) + "\n")

    print("Diagram fact creation completed.")
    print(f"Relationships created: {len(facts)}")
    print("Extraction method: manual")
    print(f"Output file: {OUTPUT_FILE}")


if __name__ == "__main__":
    build_diagram_facts()
