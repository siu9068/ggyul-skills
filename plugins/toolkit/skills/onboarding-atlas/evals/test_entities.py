"""Static evidence must describe persisted fields and literal enum values only."""
from pathlib import Path
import sys
import tempfile
import unittest

from fixtures import STAYHUB

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import entities


class EntityScan(unittest.TestCase):
    def repo(self, files):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        for name, body in files.items():
            file = root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(body, encoding="utf-8")
        return root

    def test_stayhub(self):
        repo = self.repo(STAYHUB)
        found = entities.scan(repo)
        self.assertEqual(set(found['tables']), {
            'users', 'listings', 'payments', 'payouts', 'reservations', 'reviews'})
        self.assertEqual(len(found['columns']), 44)
        self.assertEqual(found['columns']['users.id'], ['apps/api/src/auth/user.entity.ts:6'])
        self.assertEqual(len(found['enums']), 10)
        self.assertIn('ReservationStatus.CHECKED_IN', found['enums'])
        cols = entities.schema(repo)
        self.assertEqual(cols['users.id'].type, 'uuid')
        self.assertTrue(cols['users.id'].pk)
        self.assertFalse(cols['listings.host_id'].fk)  # an ID alone is not a constraint

    def test_inherited_columns_explicit_joins_and_enum_values(self):
        repo = self.repo({
            'base.entity.ts': """import { PrimaryGeneratedColumn } from 'typeorm'
export abstract class Base { @PrimaryGeneratedColumn() id!: number }
export abstract class Timestamped extends Base {
  @CreateDateColumn({ ...STAMP }) @Expose() createdAt!: Date
}
""",
            'config.ts': """const db = { type: 'postgres', namingStrategy: new SnakeNamingStrategy() }
export const STAMP = { type: 'timestamptz', precision: 3 } as const""",
            'enums.ts': """export const Stage = { OPEN: 'OPEN', CLOSED: 'CLOSED' } as const
export enum Action { Save = 'SAVE' }
// export enum Nope { PHANTOM = 'PHANTOM' }
export const labels = { READY: 'Display only' } as const""",
            'models.entity.ts': """import { Entity, Column } from 'typeorm'
@Entity('people')
class Person extends Base {}
/* @Entity('fake') class Fake {} */
@Entity()
@Index(['stage'])
class CaseFile extends Timestamped {
  @Column({ type: 'enum', enumName: 'stage_code', enum: Stage }) stage!: Stage
  @Column({ name: 'owner', type: 'int', comment: 'link (owner)' }) ownerId!: number
  @ManyToOne(() => Person)
  @JoinColumn({name:'owner'}) person!: Person
  @ManyToMany(() => Person)
  @JoinTable({ name: 'watchers', joinColumn: { name: 'case_id', referencedColumnName: 'id' },
      inverseJoinColumn: { name: 'person_id', referencedColumnName: 'id' } })
  watchers!: Person[]
  get displayName() { return "@Column() ghost: string" }
}
""",
            'node_modules/lib/ignore.entity.ts': "@Entity() class Invalid {}",
        })
        found = entities.scan(repo)
        self.assertEqual(set(found['tables']), {'people', 'case_file', 'watchers'})
        self.assertEqual(set(found['enums']), {'Stage.OPEN', 'Stage.CLOSED', 'Action.SAVE'})
        self.assertEqual(entities.column_types(repo), {
            'people.id': 'integer', 'case_file.id': 'integer',
            'case_file.created_at': 'timestamp with time zone', 'case_file.stage': 'stage_code',
            'case_file.owner': 'integer', 'watchers.case_id': 'integer', 'watchers.person_id': 'integer'})
        cols = entities.schema(repo)
        self.assertEqual(cols['case_file.owner'].fk, 'people.id')
        self.assertEqual(cols['watchers.case_id'].fk, 'case_file.id')
        self.assertTrue(cols['watchers.person_id'].pk)
        self.assertEqual(found['columns']['case_file.id'], ['base.entity.ts:2'])

    def test_omit_dynamic_data_and_resolve_only_declared_primary(self):
        repo = self.repo({'example.ts': """import { Entity } from 'typeorm'
const db = {type: 'postgres'}
@Entity(tableName) class Dynamic { @Column() guess: number }
@Entity() class Owner {
  @PrimaryColumn('uuid', { name: 'owner_key' }) key: string
  @Column('text') id: string
}
@Entity() class Record {
  @Column({ name: getName() }) guessedName: string
  @Column({ type: getType() }) dynamicType: string
  @Column({ type: 'text', array: true }) notes: string[]
  @ManyToOne(() => Owner)
  @JoinColumn({ name: 'owner_key' }) owner: Owner
}
"""})
        found = entities.scan(repo)
        self.assertEqual(set(found["tables"]), {"owner", "record"})
        self.assertNotIn("record.guessedName", found["columns"])
        self.assertNotIn("record.dynamicType", entities.column_types(repo))
        cols = entities.schema(repo)
        self.assertEqual(cols["record.notes"].type, "text[]")
        self.assertEqual(cols["record.owner_key"].fk, "owner.owner_key")


if __name__ == "__main__":
    unittest.main()
