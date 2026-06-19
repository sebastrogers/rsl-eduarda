export interface Article {
  id: number;
  title: string;
  author: string;
  authors: string[];
  journal: string;
  year: number;
  source: string;
  citations: number;
  doi: string;
  abstract: string;
  cluster: number;
  clusterLabel: string;
  clusterColor: string;
  countries: { iso: string; name: string }[];
  institutions: string[];
  keywords: string[];
}

export interface GraphLink {
  source: number;
  target: number;
  value: number;
}

export interface ClusterMeta {
  id: number;
  label: string;
  color: string;
  count: number;
}

export interface GraphData {
  nodes: Article[];
  links: GraphLink[];
  clusters: ClusterMeta[];
}
