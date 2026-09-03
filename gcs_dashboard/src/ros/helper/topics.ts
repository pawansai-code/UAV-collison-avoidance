export function topicName(
  namespace: string,
  topic: string
): string {

  const normalizedNamespace = namespace.replace(/\/+$/, "");
  const normalizedTopic = topic.replace(/^\/+/, "");

  if (!normalizedNamespace) {
    return `/${normalizedTopic}`;
  }

  return `${normalizedNamespace}/${normalizedTopic}`;
}