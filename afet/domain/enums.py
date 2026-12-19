"""Domain enumerations for AFET."""

from __future__ import annotations

from enum import Enum


class DeviceType(str, Enum):
    """Industrial device categories."""

    PLC = "PLC"
    HMI = "HMI"
    REMOTE_IO = "Remote I/O"
    SERVO_DRIVE = "Servo Drive"
    INVERTER = "Inverter"
    ROBOT = "Robot"
    SENSOR = "Sensor"
    VISION_CAMERA = "Vision Camera"
    BARCODE_READER = "Barcode Reader"
    SAFETY_DEVICE = "Safety Device"
    PNEUMATIC_DEVICE = "Pneumatic Device"
    INDUSTRIAL_PC = "Industrial PC"
    NETWORK_SWITCH = "Network Switch"
    OTHER = "Other"


class Protocol(str, Enum):
    """Industrial communication protocols."""

    ETHERNET_TCP = "Ethernet TCP/IP"
    UDP = "UDP"
    MODBUS_TCP = "Modbus TCP"
    MODBUS_RTU = "Modbus RTU"
    OPC_UA = "OPC UA"
    MQTT = "MQTT"
    PROFINET = "PROFINET"
    ETHERNET_IP = "EtherNet/IP"
    ETHERCAT = "EtherCAT"
    IO_LINK = "IO-Link"
    CAN = "CAN/CAN FD"
    LIN = "LIN"
    RS232 = "RS232"
    RS485 = "RS485"
    NONE = "None"


class IoType(str, Enum):
    """I/O point types."""

    DI = "DI"
    DO = "DO"
    AI = "AI"
    AO = "AO"


class IoTestStatus(str, Enum):
    """Commissioning test statuses."""

    NOT_TESTED = "NOT_TESTED"
    PASS = "PASS"  # noqa: S105 - test status, not a credential
    FAIL = "FAIL"
    WARNING = "WARNING"
    NOT_VERIFIED = "NOT_VERIFIED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class BackupCategory(str, Enum):
    """Backup content categories."""

    PLC_PROJECT = "PLC Project"
    HMI_PROJECT = "HMI Project"
    SERVO_CONFIG = "Servo Configuration"
    ROBOT_CONFIG = "Robot Configuration"
    DEVICE_PARAMETERS = "Device Parameters"
    NETWORK_CONFIG = "Network Configuration"
    DOCUMENTATION = "Documentation"


class AlarmSeverity(str, Enum):
    """Alarm severity levels."""

    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class ChecklistType(str, Enum):
    """Acceptance checklist types."""

    FAT = "FAT"
    SAT = "SAT"
    COMMISSIONING = "Commissioning"
    ELECTRICAL = "Electrical"
    NETWORK = "Network"
    SAFETY = "Safety"


class ChecklistStatus(str, Enum):
    """Checklist lifecycle statuses."""

    DRAFT = "DRAFT"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    SIGNED_OFF = "SIGNED_OFF"


class ChecklistItemStatus(str, Enum):
    """Checklist item result statuses."""

    NOT_TESTED = "NOT_TESTED"
    PASS = "PASS"  # noqa: S105 - test status, not a credential
    FAIL = "FAIL"
    WARNING = "WARNING"
    NOT_VERIFIED = "NOT_VERIFIED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    WAIVED = "WAIVED"


class KnowledgeCategory(str, Enum):
    """Knowledge base document categories."""

    ELECTRICAL_DRAWING = "Electrical Drawing"
    PNEUMATIC_DRAWING = "Pneumatic Drawing"
    PLC_DOCUMENTATION = "PLC Documentation"
    HMI_DOCUMENTATION = "HMI Documentation"
    DATASHEET = "Datasheet"
    MANUAL = "Manual"
    WIRING_DIAGRAM = "Wiring Diagram"
    NETWORK_DIAGRAM = "Network Diagram"
    MAINTENANCE_PROCEDURE = "Maintenance Procedure"
    COMMISSIONING_RECORD = "Commissioning Record"
    OTHER = "Other"
