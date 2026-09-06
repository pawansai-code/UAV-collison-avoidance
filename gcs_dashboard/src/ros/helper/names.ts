export function buildRosName(
  namespace: string,
  name: string
): string {

  const normalizedNamespace =
    namespace.replace(/\/+$/, "");

  const normalizedName =
    name.replace(/^\/+/, "");

  if (!normalizedNamespace) {
    return `/${normalizedName}`;
  }

  return `${normalizedNamespace}/${normalizedName}`;
}