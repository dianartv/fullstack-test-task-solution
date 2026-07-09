import { apiGet } from "../../../shared/api/client";
import { AlertItem } from "../model/types";


export function getAlerts() {
  return apiGet<AlertItem[]>("/alerts");
}
