import { describe, expect, it } from 'vitest'
import { exerciseSearch } from './exerciseSearch'

const lib = (id: string, name: string, other_names: string[] = []) => ({ id, name, other_names, measures: [] })
const lib3 = { name: 'Romanian Deadlift (Barbell)', library_exercise_id: '3', custom_exercise_id: null }
const clean = { name: 'Clean (Barbell)', library_exercise_id: '5', custom_exercise_id: null }
const search = exerciseSearch({
  library: [
    lib('1', 'Bench Press (Barbell)', ['bench press', 'bench']),
    lib('2', 'Chest Press (Machine)', ['machine bench press']),
    lib('3', 'Romanian Deadlift (Barbell)', ['romanian deadlift', 'rdl', 'barbell rdl']),
    lib('4', 'Bulgarian Split Squat (Dumbbell)', ['bulgarian split squat']),
    lib('5', 'Clean (Barbell)', ['clean']),
  ],
  mine: [
    { id: 'a', name: 'Barbell Clean', linked_library_exercise_id: '5', primary_muscles: [], measures: [] },
    { id: 'd', name: 'Olympic Pull', linked_library_exercise_id: '5', primary_muscles: [], measures: [] },
    { id: 'b', name: 'Zercher Squat', linked_library_exercise_id: null, primary_muscles: ['Vastus Muscles'], measures: [] },
    { id: 'c', name: 'Shoulder Press', linked_library_exercise_id: null, primary_muscles: [], measures: [] },
  ],
})
const names = (q: string) => search(q).results.map((r) => r.name)

describe('exerciseSearch', () => {
  it('finds names by the start of a word', () => {
    expect(names('bul')).toEqual(['Bulgarian Split Squat (Dumbbell)'])
  })

  it('allows typos', () => {
    expect(names('romainan')).toEqual(['Romanian Deadlift (Barbell)'])
  })

  it('allows a wider typo, such as swapped letters, only when nothing else matches', () => {
    expect(names('benhc')).toEqual(['Bench Press (Barbell)', 'Chest Press (Machine)'])
    expect(names('bench')).toEqual(['Bench Press (Barbell)', 'Chest Press (Machine)'])
  })

  it('ranks a name match above a search word match', () => {
    expect(names('bench')).toEqual(['Bench Press (Barbell)', 'Chest Press (Machine)'])
  })

  it('shows the search word that matched when the name did not', () => {
    expect(search('rdl').results).toEqual([{ ...lib3, kind: 'library', matched: 'rdl' }])
    expect(search('bench').results[0].matched).toBeNull()
  })

  it('finds a library exercise by your linked name, without a row of its own', () => {
    expect(search('olympic').results).toEqual([{ ...clean, kind: 'library', matched: 'Olympic Pull' }])
    expect(search('barbell clean').results).toEqual([{ ...clean, kind: 'library', matched: null }])
  })

  it('includes your custom exercises and unrecognized names', () => {
    expect(search('zercher').results).toEqual([{ name: 'Zercher Squat', library_exercise_id: null, custom_exercise_id: 'b', kind: 'custom', matched: null }])
    expect(search('shoulder').results).toEqual([{ name: 'Shoulder Press', library_exercise_id: null, custom_exercise_id: 'c', kind: 'unrecognized', matched: null }])
  })

  it('offers Add only when nothing has exactly the typed name', () => {
    expect(search('  bench   PRESS (barbell) ').canAdd).toBe(false)
    expect(search('barbell clean').canAdd).toBe(false)
    expect(search('bench').canAdd).toBe(true)
    expect(search(' ').canAdd).toBe(false)
  })
})
