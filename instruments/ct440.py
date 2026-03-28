"""
EXFO CT440 optical component tester driver.

Wraps the CT440_lib.dll vendor library. The DLL must be present at
ct440_automation/Library/CT440_lib.dll relative to the repository root.
"""

import csv
import os
import json
from ctypes import *
from datetime import datetime

import pandas as pd

# --------------------------------------------------------------------------
# Constants matching the C interface
# --------------------------------------------------------------------------
(LS_TunicsPlus, LS_TunicsPurity, LS_TunicsReference, LS_T100S_HP,
 LS_TunicsT100r, LS_JdsuSws, LS_Agilent, NB_SOURCE) = range(8)
(LI_1, LI_2, LI_3, LI_4) = (1, 2, 3, 4)
(DE_1, DE_2, DE_3, DE_4, DE_5) = (1, 2, 3, 4, 5)
(DISABLE, ENABLE) = (0, 1)
(Unit_mW, Unit_dBm) = (0, 1)

# --------------------------------------------------------------------------
# Load the CT440 DLL
# --------------------------------------------------------------------------
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DLL_PATH = os.path.join(_REPO_ROOT, "ct440_automation", "Library", "CT440_lib.dll")

os.add_dll_directory(os.path.dirname(_DLL_PATH))
CT440_lib = windll.LoadLibrary(_DLL_PATH)

# Error buffers
tcError = create_string_buffer(1024)
strRet = create_string_buffer(1024)

# --------------------------------------------------------------------------
# Declare argtypes / restypes
# --------------------------------------------------------------------------
CT440_lib.CT440_Init.restype = c_uint64
CT440_lib.CT440_Init.argtypes = [POINTER(c_int32)]

CT440_lib.CT440_CheckConnected.restype = c_int32
CT440_lib.CT440_CheckConnected.argtypes = [c_uint64]

CT440_lib.CT440_Close.restype = c_int32
CT440_lib.CT440_Close.argtypes = [c_uint64]

CT440_lib.CT440_GetNbInputs.restype = c_int32
CT440_lib.CT440_GetNbInputs.argtypes = [c_uint64]

CT440_lib.CT440_GetNbDetectors.restype = c_int32
CT440_lib.CT440_GetNbDetectors.argtypes = [c_uint64]

CT440_lib.CT440_SetLaser.restype = c_int32
CT440_lib.CT440_SetLaser.argtypes = (
    c_uint64, c_uint64, c_uint64, c_uint64, c_uint64, c_uint64,
    c_double, c_double, c_uint64,
)

CT440_lib.CT440_SetScan.restype = c_int32
CT440_lib.CT440_SetScan.argtypes = (
    c_uint64, c_double, c_double, c_double, POINTER(c_uint32),
)

CT440_lib.CT440_SetDetectorArray.restype = c_int32
CT440_lib.CT440_SetDetectorArray.argtypes = (
    c_uint64, c_uint64, c_uint64, c_uint64, c_uint64,
)

CT440_lib.CT440_ScanStart.retype = c_uint32
CT440_lib.CT440_ScanStart.argtypes = (c_uint64, c_uint64)

CT440_lib.CT440_ScanSavePowerResampledFile.restype = c_uint32
CT440_lib.CT440_ScanSavePowerResampledFile.argtypes = (c_uint64, POINTER(c_char))

CT440_lib.CT440_ScanSaveWavelengthResampledFile.restype = c_uint32
CT440_lib.CT440_ScanSaveWavelengthResampledFile.argtypes = (c_uint64, POINTER(c_char))


# --------------------------------------------------------------------------
# Config loader
# --------------------------------------------------------------------------
def loadConfig(config_file: str):
    """Load CT440 + Keithley parameters from a JSON config file."""
    with open(config_file, "r") as f:
        cfg = json.load(f)

    return (
        cfg["DUT"],
        cfg["MIN_VOLTAGE"],
        cfg["MAX_VOLTAGE"],
        cfg["NUM_POINTS"],
        cfg["CURRENT_COMPLIANCE"],
        cfg["HOLD_VOLTAGE"],
        cfg["WL_START"],
        cfg["WL_END"],
        cfg["SCAN_RESOLUTION"],
        cfg["LASER_POWER"],
        cfg["SAVE_DIR"],
    )


# --------------------------------------------------------------------------
# CT440 instrument functions
# --------------------------------------------------------------------------
def init():
    """Initialize CT440 and verify connection. Returns uiHandle."""
    iError = c_int32(0)
    uiHandle = c_uint64(CT440_lib.CT440_Init(byref(iError)))
    print(f"iError: {iError.value}")

    if iError.value == 0:
        if CT440_lib.CT440_CheckConnected(uiHandle) == 1:
            print("CT440 connected successfully")
            return uiHandle
        else:
            print("CT440 connection failed.")
            return -1
    else:
        print("CT440 initialization error.")
        return -2


def setLaser(handle, laserPort=LI_1, eEnable=ENABLE, gpibInterfaceID=0,
             gpibID=10, laserType=LS_T100S_HP, wlMin=None, wlMax=None,
             laserSpeed=100, config_file=None):
    """Set laser parameters. Reads defaults from config if not specified."""
    if config_file:
        (_, _, _, _, _, _, WL_START, WL_END, _, _, _) = loadConfig(config_file)
        if wlMin is None:
            wlMin = WL_START
        if wlMax is None:
            wlMax = WL_END

    if handle.value > 0:
        if eEnable == DISABLE:
            turnOffStatus = CT440_lib.CT440_CmdLaser(handle, laserPort, DISABLE, 1290.0, 0.0)
            if turnOffStatus == 0:
                print("Laser Turned off")
                return 0
            elif turnOffStatus == -1:
                print("Invalid uiHandle or invalid eLaser or interrupted laser connection")
                return -1
            else:
                print("Operation failed due to invalid dPower")
                return -2

        if CT440_lib.CT440_SetLaser(handle, laserPort, eEnable, gpibInterfaceID,
                                     gpibID, laserType, wlMin, wlMax, laserSpeed) == 0:
            print("Laser configuration successful")
            return 0
        else:
            print("Laser configuration failed")
            return -1
    else:
        print("CT440 connection error")
        return -2


def setScan(handle, power=None, wlStart=None, wlEnd=None, res=None,
            config_file=None):
    """Set scan parameters. Reads defaults from config if not specified."""
    if config_file:
        (_, _, _, _, _, _, WL_START, WL_END, SCAN_RES, LASER_POWER, _) = loadConfig(config_file)
        if wlStart is None:
            wlStart = WL_START
        if power is None:
            power = LASER_POWER
        if wlEnd is None:
            wlEnd = WL_END
        if res is None:
            res = SCAN_RES

    if handle.value > 0:
        if CT440_lib.CT440_SetScan(handle, c_double(power), c_double(wlStart),
                                    c_double(wlEnd), byref(c_uint32(res))) == 0:
            print("Scan parameters set successfully")
            return 0
        else:
            print("Scan parameters setting failed")
            return -1
    else:
        print("CT440 connection error")
        return -2


def setDetector(handle, det2=DISABLE, det3=DISABLE, det4=DISABLE, analogIn=ENABLE):
    """Enable/disable detectors in the detector array."""
    if handle.value > 0:
        if CT440_lib.CT440_SetDetectorArray(handle, det2, det3, det4, analogIn) == 0:
            print("Detector array set successfully")
            return 0
        else:
            print("Detector array setting failed")
            return -1
    else:
        print("CT440 connection error")
        return -2


def updateRef(handle, detectorNum=DE_1):
    """Reference a single CT440 detector (must be called after setup)."""
    if handle.value > 0:
        doScan(handle, ENABLE)
        if CT440_lib.CT440_UpdateCalibration(handle, detectorNum) == 0:
            print("Reference updated successfully")
            return 0
        else:
            print("Reference update failed")
            return -1
    else:
        print("CT440 connection error")
        return -2


def doScan(handle, detectorReferencing=DISABLE):
    """Perform a scan and wait for end."""
    global scanError
    if handle.value > 0:
        CT440_lib.CT440_ScanStart(handle, detectorReferencing)
        scanError = CT440_lib.CT440_ScanWaitEnd(handle, tcError)
        if scanError == 0:
            print("Scan successful")
            return 0
        else:
            print("Error: " + repr(tcError.value))
            return -1
    else:
        print("CT440 connection error")
        return -2


def saveScan(handle, saveDir, dut_name="DUT", scanNum=0, sweepIndex=0, channel=0):
    """
    Save scan data to CSV with columns 'Wavelength' and 'Level'.

    Args:
        handle: CT440 handle
        saveDir: directory to save into
        dut_name: DUT identifier for filename
        scanNum: voltage/scan index
        sweepIndex: sweep iteration index
        channel: Keithley channel identifier

    Returns:
        Path to saved CSV, or negative error code.
    """
    if handle.value > 0:
        if scanError == 0:
            save_path = os.path.join(saveDir, f"power{scanNum}.txt")
            with open(save_path, "w") as save_file:
                save_pathabs = os.path.abspath(save_file.name)

            save_status = CT440_lib.CT440_ScanSavePowerResampledFile(
                handle, save_pathabs.encode("UTF-8")
            )

            if save_status == 0:
                # Convert txt -> csv
                with open(save_pathabs, "r") as powers:
                    lines = powers.readlines()

                csv_tmp = os.path.join(saveDir, f"power{scanNum}.csv")
                with open(csv_tmp, "w", newline="") as csvfile:
                    writer = csv.writer(csvfile)
                    for line in lines:
                        writer.writerow(line.split())

                with open(csv_tmp, "r", newline="") as csvfile:
                    df = pd.read_csv(csvfile, header=None)
                    df.rename(columns={0: "Wavelength", 1: "data1",
                                       2: "Level", 3: "data3"}, inplace=True)
                    df.drop(columns=["data1", "data3"], inplace=True, axis=1)

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    scan_label = str(round(scanNum, 2)).replace(".", "_")
                    datacsv = os.path.join(
                        saveDir,
                        f"{dut_name}_{timestamp}_meas{sweepIndex}_CH{channel}_{scan_label}.csv"
                    )
                    df.to_csv(datacsv, index=False)

                os.remove(csv_tmp)
                os.remove(save_pathabs)
                print(f"Save {scanNum} successful")
                return datacsv
            else:
                print("Save failed")
                return -1
        else:
            print("Scan failed. No new data to save.")
            return -3
    else:
        print("CT440 connection error")
        return -2


def close(handle):
    """Close CT440 connection."""
    if handle.value > 0:
        if CT440_lib.CT440_Close(handle) == 0:
            print("CT440 Close operation successful")
            return 0
        else:
            print("CT440 Close operation failed")
            return -1
    else:
        return -2
