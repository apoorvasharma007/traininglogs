// Telling exercises apart: by id, never by name.
import { api } from '@/lib/api'
import type { ExerciseRef, ExercisesOut, NamedExercise } from '@/lib/types'

/** An exercise not picked yet. */
export const NO_EXERCISE: ExerciseRef = { library_exercise_id: null, custom_exercise_id: null }

/** One string per exercise, "" when none is picked: for comparing, list keys and addresses. */
export function refKey(e: ExerciseRef): string {
  return e.library_exercise_id ?? e.custom_exercise_id ?? ''
}

export const sameExercise = (a: ExerciseRef, b: ExerciseRef) => refKey(a) === refKey(b)

/** Just the ids, which is all a save sends. */
export function refOf({ library_exercise_id, custom_exercise_id }: ExerciseRef): ExerciseRef {
  return { library_exercise_id, custom_exercise_id }
}

export function namedExercise(e: NamedExercise): NamedExercise {
  return { name: e.name, ...refOf(e) }
}

/** The ids as a query string, for the endpoints that read one or more exercises. */
export function exerciseQuery(list: ExerciseRef[]): string {
  return list
    .map((e) => (e.library_exercise_id ? `library_exercise_id=${e.library_exercise_id}` : `custom_exercise_id=${e.custom_exercise_id}`))
    .join('&')
}

/** A lift's screen: /progress/library/<id> or /progress/custom/<id>. */
export function liftPath(e: ExerciseRef): string {
  return `/progress/${e.library_exercise_id ? 'library' : 'custom'}/${refKey(e)}`
}

/** The library and your own exercises. Downloaded when the app opens and kept, so the picker
 *  still lists them when the signal drops mid-workout. */
export const exercisesQuery = {
  queryKey: ['exercises'],
  queryFn: () => api<ExercisesOut>('/exercises'),
  gcTime: Infinity,
}
