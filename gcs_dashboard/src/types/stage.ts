export const MissionStage = {
  PREVIEW: 0,
  SURVEY: 1,
  DELIVERY: 2,
  REPORT: 3,
} as const;

export type MissionStage = (typeof MissionStage)[keyof typeof MissionStage];
