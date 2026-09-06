import {
  useCallback,
  useState,
} from "react";

import {
  parseKmlBoundary,
} from "../mission/parser/kmlParser";

import {
  isKmlFile,
} from "../mission/parser/kmlFile";

import type {
  MissionBoundary,
} from "../mission/types";

interface UseMissionFileReturn {

  file: File | null;

  boundary: MissionBoundary | null;

  error: string | null;

  loading: boolean;

  selectFile: (
    file: File
  ) => Promise<void>;

  clear: () => void;
}

export function useMissionFile():
  UseMissionFileReturn {

  const [file, setFile] =
    useState<File | null>(null);

  const [boundary, setBoundary] =
    useState<MissionBoundary | null>(
      null
    );

  const [error, setError] =
    useState<string | null>(null);

  const [loading, setLoading] =
    useState(false);

  const selectFile =
    useCallback(
      async (
        selectedFile: File
      ): Promise<void> => {

        setLoading(true);
        setError(null);

        try {

          if (!isKmlFile(selectedFile)) {
            throw new Error(
              "Please select a KML file"
            );
          }

          const kml =
            await selectedFile.text();

          const parsedBoundary =
            parseKmlBoundary(kml);

          setFile(selectedFile);
          setBoundary(parsedBoundary);

        } catch (error) {

          setFile(null);
          setBoundary(null);

          setError(
            error instanceof Error
              ? error.message
              : "Failed to parse KML"
          );

        } finally {

          setLoading(false);
        }

      },
      []
    );

  const clear =
    useCallback(() => {

      setFile(null);
      setBoundary(null);
      setError(null);

    }, []);

  return {
    file,
    boundary,
    error,
    loading,
    selectFile,
    clear,
  };
}