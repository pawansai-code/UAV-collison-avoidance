import MissionMap from "./MissionMap";

import {
  useMissionUploader,
} from "../hooks/useMissionUploader";

import {
  useBoundarySplitter,
} from "../hooks/useBoundarySplitter";

import {
  getBoundaryPoints,
  droneBoundaryToMissionBoundary,
} from "../mission/boundary/boundary";


interface MissionUploaderProps {
  droneCount: number;
}


export default function MissionUploader({
  droneCount,
}: MissionUploaderProps) {

  const {
    file,
    boundary,

    loading,
    fileError,

    feedback,
    result,
    missionError,

    missionRunning,

    handleFileChange,
    startMission,
    cancel,
  } = useMissionUploader();


  const {
    status:
      splitStatus,

    droneBoundaries,

    error:
      splitError,

    split:
      splitBoundary,
  } = useBoundarySplitter();


  const canSplit =
    boundary !== null &&
    !loading &&
    !missionRunning &&
    splitStatus !== "splitting";


  const handleSplitBoundary =
    (): void => {

      if (!boundary) {
        return;
      }


      const boundaryPoints =
        getBoundaryPoints(
          boundary
        );


      splitBoundary(
        droneCount,
        boundaryPoints
      );
    };


  return (
    <div>

      <h2>
        Mission
      </h2>


      <input
        type="file"
        accept=".kml"
        onChange={
          handleFileChange
        }
        disabled={
          missionRunning ||
          splitStatus === "splitting"
        }
      />


      {loading && (
        <p>
          Loading mission...
        </p>
      )}


      {fileError && (
        <p>
          {fileError}
        </p>
      )}


      {file && (
        <p>
          Selected: {file.name}
        </p>
      )}


      {boundary && (
        <>
          <h3>
            Original Mission Boundary
          </h3>

          <MissionMap
            boundary={
              boundary
            }
          />
        </>
      )}


      {boundary && (
        <div>

          <p>
            Drones: {droneCount}
          </p>


          <button
            onClick={
              handleSplitBoundary
            }
            disabled={!canSplit}
          >

            {splitStatus === "splitting"
              ? "Splitting Boundary..."
              : "Split Boundary"
            }

          </button>

        </div>
      )}


      {splitError && (
        <p>
          {splitError}
        </p>
      )}


      {droneBoundaries && (
        <div>

          <h3>
            Drone Boundaries
          </h3>


          {droneBoundaries.map(
            (
              droneBoundary,
              index
            ) => {

              const missionBoundary =
                droneBoundaryToMissionBoundary(
                  droneBoundary
                );


              return (
                <section
                  key={index}
                >

                  <h4>
                    Drone {index + 1}
                  </h4>


                  <MissionMap
                    boundary={
                      missionBoundary
                    }
                  />

                </section>
              );
            }
          )}

        </div>
      )}


      {boundary &&
        splitStatus === "succeeded" &&
        !missionRunning && (
        <button
          onClick={
            startMission
          }
        >
          Start Mission
        </button>
      )}


      {missionRunning && (
        <button
          onClick={
            cancel
          }
        >
          Cancel Mission
        </button>
      )}


      {feedback && (
        <div>

          <p>
            Progress:{" "}
            {feedback.progress}%
          </p>

          <p>
            State:{" "}
            {feedback.state}
          </p>

          <p>
            Task:{" "}
            {feedback.current_task}
          </p>

        </div>
      )}


      {result && (
        <p>
          {result.message}
        </p>
      )}


      {missionError && (
        <p>
          {missionError}
        </p>
      )}

    </div>
  );
}