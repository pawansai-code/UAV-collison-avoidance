export function isKmlFile(
  file: File
): boolean {

  return file.name
    .toLowerCase()
    .endsWith(".kml");
}