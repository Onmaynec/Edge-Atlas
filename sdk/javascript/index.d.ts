export type Json = null | boolean | number | string | Json[] | {[key:string]:Json};
export type TypedValue = {kind:string;value:Json};
export interface AtlasCase {
  id:string; category:string; operation:string; schema_version:string; introduced_in:string;
  tags:string[]; input:TypedValue;
  expectations:[{scope:string; profile:string; reference:string; assertion:'equals'; value:TypedValue}];
  [key:string]:unknown;
}
export interface Filters {
  category?:string; operation?:string; version?:string; scope?:string; profile?:string;
  reference?:string; tag?:string; caseId?:string;
}
export const VERSION:string;
export const SUPPORTED_SCHEMAS:readonly string[];
export class DatasetError extends Error {}
export function iterJsonl(path:string,filters?:Filters):AsyncGenerator<AtlasCase>;
export function readJsonl(path:string,filters?:Filters):AtlasCase[];
export function selectCases(cases:Iterable<AtlasCase>,filters?:Filters):AtlasCase[];
export function checkCase(c:AtlasCase,evaluator:(c:AtlasCase)=>TypedValue|Promise<TypedValue>):Promise<TypedValue>;
export class Dataset {
  readonly path:string; readonly version:string; readonly count:number;
  static open(directory:string):Promise<Dataset>;
  iterCases(filters?:Filters):AsyncGenerator<AtlasCase>;
  select(filters?:Filters):Promise<AtlasCase[]>;
}
