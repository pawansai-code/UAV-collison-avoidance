import {
  useCallback,
} from "react";

import {
  useMission,
} from "./useMission";

import {
  useMissionFile,
} from "./useMissionFile";

import {
  getBoundaryPoints,
} from "../mission/boundary/boundary";

export function useMissionUploader() {

  const missionFile =
    useMissionFile();

  const mission =
    useMission();

  const {
    file,
    boundary,
    error: fileError,
    loading,
    selectFile,
    clear,
  } = missionFile;

  const {
    status,
    feedback,
    result,
    error: missionError,
    start,
    cancel,
  } = mission;

  const missionRunning =
    status === "running";

  const boundaryPoints =
    boundary
      ? getBoundaryPoints(boundary)
      : null;

  const handleFileChange =
    useCallback(
      async (
        event: React.ChangeEvent<HTMLInputElement>
      ): Promise<void> => {

        const selectedFile =
          event.target.files?.[0];

        if (!selectedFile) {
          return;
        }

        await selectFile(
          selectedFile
        );
      },
      [selectFile]
    );

  const startMission =
    useCallback((): void => {

      if (!boundary || !boundaryPoints) {
        return;
      }

      start({
        mission_id:
          file?.name ?? "mission",

        boundary:
          boundaryPoints,
      });

    }, [
      boundary,
      boundaryPoints,
      file,
      start,
    ]);

  return {
    file,
    boundary,

    loading,
    fileError,

    status,
    feedback,
    result,
    missionError,

    missionRunning,

    handleFileChange,
    startMission,
    cancel,
    clear,
  };
}