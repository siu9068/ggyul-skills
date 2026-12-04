#!/usr/bin/env python3
"""Build the two eval fixture repos: python3 fixtures.py <outdir>

stayhub     web product: NestJS API + Next.js web, 3 roles, a 7-state reservation, cryptic columns,
            a payment webhook, two cron jobs. The README is deliberately thin.
ledger-cli  no UI, no roles: a Python CLI over SQLite with a run lifecycle. Tests the skip path.

Facts planted here are the answer keys in keys/*.json.
"""
import os, subprocess, sys

STAYHUB = {
"README.md": """# stayhub

Monorepo. `apps/api` (NestJS), `apps/web` (Next.js).

    docker compose up -d
    pnpm install
    pnpm --filter api migration:run
    pnpm dev
""",
"package.json": '{ "name": "stayhub", "private": true, "packageManager": "pnpm@12.25.1", "scripts": { "dev": "pnpm -r --parallel dev" } }\n',
"pnpm-workspace.yaml": 'packages:\n  - "apps/*"\n',
"docker-compose.yml": """services:
  postgres:
    image: postgres:17
    ports: ["5432:5432"]
    environment: { POSTGRES_DB: stayhub, POSTGRES_PASSWORD: local }
  redis:
    image: redis:8
    ports: ["6379:6379"]
""",
".env.example": "DATABASE_URL=\nREDIS_URL=\nJWT_SECRET=\nPAYGATE_SECRET=\nPAYGATE_API_URL=\nS3_BUCKET=\nNEXT_PUBLIC_API_URL=\n",
".github/workflows/deploy.yml": """name: deploy
on:
  push:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: pnpm install --frozen-lockfile
      - run: pnpm -r test
  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t $ECR_REPO/stayhub-api:$GITHUB_SHA apps/api
      - run: docker push $ECR_REPO/stayhub-api:$GITHUB_SHA
      - run: aws ecs update-service --cluster stayhub-prod --service api --force-new-deployment
      - run: pnpm --filter web exec vercel deploy --prod
""",
"apps/api/package.json": '{ "name": "api", "private": true, "scripts": { "dev": "nest start --watch", "test": "jest", "migration:run": "typeorm migration:run -d src/data-source.ts" }, "dependencies": { "@nestjs/common": "^12.0.0", "@nestjs/core": "^12.0.0", "@nestjs/schedule": "^6.0.0", "@nestjs/typeorm": "^12.0.0", "typeorm": "^0.3.31", "pg": "^8.23.0", "ioredis": "^5.6.0", "@aws-sdk/client-s3": "^3.900.0" } }\n',
"apps/api/src/main.ts": """import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule, { rawBody: true });
  app.setGlobalPrefix('api');
  await app.listen(4000);
}
void bootstrap();
""",
"apps/api/src/app.module.ts": """import { Module } from '@nestjs/common';
import { ScheduleModule } from '@nestjs/schedule';
import { AuthModule } from './auth/auth.module';
import { ListingModule } from './listing/listing.module';
import { ReservationModule } from './reservation/reservation.module';
import { PaymentModule } from './payment/payment.module';
import { PayoutModule } from './payout/payout.module';
import { ReviewModule } from './review/review.module';
import { AdminModule } from './admin/admin.module';

@Module({
  imports: [ScheduleModule.forRoot(), AuthModule, ListingModule, ReservationModule, PaymentModule, PayoutModule, ReviewModule, AdminModule],
})
export class AppModule {}
""",
"apps/api/src/auth/role.enum.ts": "export enum Role {\n  GUEST = 'GUEST',\n  HOST = 'HOST',\n  ADMIN = 'ADMIN',\n}\n",
"apps/api/src/auth/roles.guard.ts": """import { CanActivate, ExecutionContext, Injectable, SetMetadata } from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import { Role } from './role.enum';

export const Roles = (...roles: Role[]) => SetMetadata('roles', roles);

@Injectable()
export class RolesGuard implements CanActivate {
  constructor(private readonly reflector: Reflector) {}

  canActivate(ctx: ExecutionContext): boolean {
    const allowed = this.reflector.get<Role[]>('roles', ctx.getHandler());
    if (!allowed) return true;
    const { user } = ctx.switchToHttp().getRequest();
    return allowed.includes(user.role);
  }
}
""",
"apps/api/src/auth/auth.controller.ts": """import { Body, Controller, Post } from '@nestjs/common';
import { AuthService } from './auth.service';

@Controller('auth')
export class AuthController {
  constructor(private readonly auth: AuthService) {}

  @Post('signup')
  signup(@Body() dto: { email: string; password: string; asHost?: boolean }) {
    return this.auth.signup(dto);
  }

  // Returns a JWT { sub, role } valid for 12h. The web app keeps it in an httpOnly cookie named sh_token.
  @Post('login')
  login(@Body() dto: { email: string; password: string }) {
    return this.auth.login(dto);
  }
}
""",
"apps/api/src/auth/user.entity.ts": """import { Column, CreateDateColumn, Entity, PrimaryGeneratedColumn } from 'typeorm';
import { Role } from './role.enum';

@Entity('users')
export class User {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column({ unique: true }) email: string;
  @Column() pw_hash: string;
  @Column({ type: 'varchar', default: Role.GUEST }) role: Role;
  @Column({ nullable: true }) bank_acct_no: string;
  @Column({ default: 'N' }) susp_yn: string;
  @CreateDateColumn() created_at: Date;
}
""",
"apps/api/src/listing/listing.entity.ts": """import { Column, Entity, PrimaryGeneratedColumn } from 'typeorm';

@Entity('listings')
export class Listing {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column() host_id: string;
  @Column() title: string;
  @Column('int') nightly_price: number;
  @Column('int') max_guests: number;
  @Column({ length: 1, default: 'D' }) st_cd: string;
  @Column('simple-array', { default: '' }) photo_keys: string[];
}
""",
"apps/api/src/listing/listing.controller.ts": """import { Body, Controller, Get, Param, Patch, Post, Query, Req, UseGuards } from '@nestjs/common';
import { Role } from '../auth/role.enum';
import { Roles, RolesGuard } from '../auth/roles.guard';
import { ListingService } from './listing.service';

@Controller('listings')
@UseGuards(RolesGuard)
export class ListingController {
  constructor(private readonly listings: ListingService) {}

  @Get()
  search(@Query() q: { city?: string; checkIn?: string; checkOut?: string; guests?: number }) {
    return this.listings.search(q);
  }

  @Get(':id')
  detail(@Param('id') id: string) {
    return this.listings.detail(id);
  }

  @Post()
  @Roles(Role.HOST)
  create(@Req() req, @Body() dto) {
    return this.listings.create(req.user.id, dto);
  }

  @Patch(':id/publish')
  @Roles(Role.HOST)
  publish(@Req() req, @Param('id') id: string) {
    return this.listings.setStatus(req.user.id, id, 'A');
  }

  @Post(':id/photos/presign')
  @Roles(Role.HOST)
  presign(@Req() req, @Param('id') id: string) {
    return this.listings.presignPhoto(req.user.id, id);
  }
}
""",
"apps/api/src/listing/listing.service.ts": """import { ForbiddenException, Injectable } from '@nestjs/common';
import { S3Client, PutObjectCommand } from '@aws-sdk/client-s3';
import { getSignedUrl } from '@aws-sdk/s3-request-presigner';
import { Repository } from 'typeorm';
import { Listing } from './listing.entity';

@Injectable()
export class ListingService {
  private readonly s3 = new S3Client({});
  constructor(private readonly repo: Repository<Listing>) {}

  search(q: { city?: string; guests?: number }) {
    // Only st_cd = 'A' shows up in search. 'D' is not yet published, 'H' was taken down.
    return this.repo.find({ where: { st_cd: 'A' } });
  }

  detail(id: string) {
    return this.repo.findOneByOrFail({ id });
  }

  create(hostId: string, dto: Partial<Listing>) {
    return this.repo.save({ ...dto, host_id: hostId, st_cd: 'D' });
  }

  async setStatus(actorId: string, id: string, st: 'A' | 'H') {
    const listing = await this.repo.findOneByOrFail({ id });
    if (st === 'A' && listing.host_id !== actorId) throw new ForbiddenException();
    listing.st_cd = st;
    return this.repo.save(listing);
  }

  async presignPhoto(hostId: string, id: string) {
    const key = `listings/${id}/${Date.now()}.jpg`;
    const url = await getSignedUrl(this.s3, new PutObjectCommand({ Bucket: process.env.S3_BUCKET, Key: key }), { expiresIn: 300 });
    return { key, url };
  }
}
""",
"apps/api/src/reservation/reservation-status.ts": """export enum ReservationStatus {
  PENDING = 'PENDING',
  PAID = 'PAID',
  CONFIRMED = 'CONFIRMED',
  CHECKED_IN = 'CHECKED_IN',
  COMPLETED = 'COMPLETED',
  CANCELLED = 'CANCELLED',
  EXPIRED = 'EXPIRED',
}

export const ALLOWED: Record<ReservationStatus, ReservationStatus[]> = {
  PENDING: [ReservationStatus.PAID, ReservationStatus.EXPIRED],
  PAID: [ReservationStatus.CONFIRMED, ReservationStatus.CANCELLED],
  CONFIRMED: [ReservationStatus.CHECKED_IN, ReservationStatus.CANCELLED],
  CHECKED_IN: [ReservationStatus.COMPLETED],
  COMPLETED: [],
  CANCELLED: [],
  EXPIRED: [],
};

export const HOLD_MINUTES = 15;
export const CANCEL_CUTOFF_HOURS = 24;
""",
"apps/api/src/reservation/reservation.entity.ts": """import { Column, CreateDateColumn, Entity, PrimaryGeneratedColumn } from 'typeorm';
import { ReservationStatus } from './reservation-status';

@Entity('reservations')
export class Reservation {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column() listing_id: string;
  @Column() guest_id: string;
  @Column('date') check_in: string;
  @Column('date') check_out: string;
  @Column('int') guest_cnt: number;
  @Column('int') total_amt: number;
  @Column({ type: 'varchar', default: ReservationStatus.PENDING }) status: ReservationStatus;
  @Column('timestamptz') hold_exp_at: Date;
  @Column({ nullable: true }) cncl_rsn: string;
  @CreateDateColumn() created_at: Date;
}
""",
"apps/api/src/reservation/reservation.controller.ts": """import { Body, Controller, Get, Param, Post, Req, UseGuards } from '@nestjs/common';
import { Role } from '../auth/role.enum';
import { Roles, RolesGuard } from '../auth/roles.guard';
import { ReservationService } from './reservation.service';

@Controller('reservations')
@UseGuards(RolesGuard)
export class ReservationController {
  constructor(private readonly reservations: ReservationService) {}

  @Post()
  @Roles(Role.GUEST)
  create(@Req() req, @Body() dto: { listingId: string; checkIn: string; checkOut: string; guestCnt: number }) {
    return this.reservations.create(req.user.id, dto);
  }

  @Get('mine')
  @Roles(Role.GUEST)
  mine(@Req() req) {
    return this.reservations.listForGuest(req.user.id);
  }

  @Get('hosting')
  @Roles(Role.HOST)
  hosting(@Req() req) {
    return this.reservations.listForHost(req.user.id);
  }

  @Post(':id/confirm')
  @Roles(Role.HOST)
  confirm(@Req() req, @Param('id') id: string) {
    return this.reservations.confirm(req.user.id, id);
  }

  @Post(':id/check-in')
  @Roles(Role.HOST)
  checkIn(@Req() req, @Param('id') id: string) {
    return this.reservations.checkIn(req.user.id, id);
  }

  @Post(':id/cancel')
  @Roles(Role.GUEST, Role.ADMIN)
  cancel(@Req() req, @Param('id') id: string, @Body() dto: { reason?: string }) {
    return this.reservations.cancel(req.user, id, dto.reason);
  }
}
""",
"apps/api/src/reservation/reservation.service.ts": """import { BadRequestException, ConflictException, ForbiddenException, Injectable } from '@nestjs/common';
import Redis from 'ioredis';
import { Repository } from 'typeorm';
import { Role } from '../auth/role.enum';
import { Listing } from '../listing/listing.entity';
import { PaymentService } from '../payment/payment.service';
import { Reservation } from './reservation.entity';
import { ALLOWED, CANCEL_CUTOFF_HOURS, HOLD_MINUTES, ReservationStatus as S } from './reservation-status';

@Injectable()
export class ReservationService {
  constructor(
    private readonly repo: Repository<Reservation>,
    private readonly listings: Repository<Listing>,
    private readonly redis: Redis,
    private readonly payments: PaymentService,
  ) {}

  async create(guestId: string, dto: { listingId: string; checkIn: string; checkOut: string; guestCnt: number }) {
    const listing = await this.listings.findOneByOrFail({ id: dto.listingId });
    if (listing.st_cd !== 'A') throw new BadRequestException('listing not bookable');
    if (dto.guestCnt > listing.max_guests) throw new BadRequestException('too many guests');

    // One lock per night. Two guests racing for the same night: the second gets 409.
    for (const night of nights(dto.checkIn, dto.checkOut)) {
      const ok = await this.redis.set(`lock:listing:${listing.id}:${night}`, guestId, 'EX', HOLD_MINUTES * 60, 'NX');
      if (!ok) throw new ConflictException('dates just taken');
    }

    const reservation = await this.repo.save({
      listing_id: listing.id,
      guest_id: guestId,
      check_in: dto.checkIn,
      check_out: dto.checkOut,
      guest_cnt: dto.guestCnt,
      total_amt: listing.nightly_price * nights(dto.checkIn, dto.checkOut).length,
      status: S.PENDING,
      hold_exp_at: new Date(Date.now() + HOLD_MINUTES * 60_000),
    });
    const checkoutUrl = await this.payments.openCheckout(reservation);
    return { reservation, checkoutUrl };
  }

  listForGuest(guestId: string) {
    return this.repo.find({ where: { guest_id: guestId } });
  }

  async listForHost(hostId: string) {
    return this.repo.createQueryBuilder('r').innerJoin(Listing, 'l', 'l.id = r.listing_id').where('l.host_id = :hostId', { hostId }).getMany();
  }

  async markPaid(reservationId: string) {
    return this.move(await this.repo.findOneByOrFail({ id: reservationId }), S.PAID);
  }

  async confirm(hostId: string, id: string) {
    const r = await this.ownedByHost(hostId, id);
    return this.move(r, S.CONFIRMED);
  }

  async checkIn(hostId: string, id: string) {
    const r = await this.ownedByHost(hostId, id);
    return this.move(r, S.CHECKED_IN);
  }

  async cancel(actor: { id: string; role: Role }, id: string, reason?: string) {
    const r = await this.repo.findOneByOrFail({ id });
    if (actor.role === Role.GUEST) {
      if (r.guest_id !== actor.id) throw new ForbiddenException();
      const hoursLeft = (new Date(r.check_in).getTime() - Date.now()) / 3_600_000;
      if (hoursLeft < CANCEL_CUTOFF_HOURS) throw new BadRequestException('too late to cancel');
    }
    r.cncl_rsn = reason ?? (actor.role === Role.ADMIN ? 'ADMIN_FORCE' : 'GUEST_REQUEST');
    await this.move(r, S.CANCELLED);
    await this.payments.refund(r.id);
    return r;
  }

  async complete(id: string) {
    return this.move(await this.repo.findOneByOrFail({ id }), S.COMPLETED);
  }

  async expire(r: Reservation) {
    return this.move(r, S.EXPIRED);
  }

  private async ownedByHost(hostId: string, id: string) {
    const r = await this.repo.findOneByOrFail({ id });
    const listing = await this.listings.findOneByOrFail({ id: r.listing_id });
    if (listing.host_id !== hostId) throw new ForbiddenException();
    return r;
  }

  private move(r: Reservation, to: S) {
    if (!ALLOWED[r.status].includes(to)) throw new BadRequestException(`cannot go ${r.status} -> ${to}`);
    r.status = to;
    return this.repo.save(r);
  }
}

function nights(checkIn: string, checkOut: string): string[] {
  const out: string[] = [];
  for (let d = new Date(checkIn); d < new Date(checkOut); d.setDate(d.getDate() + 1)) out.push(d.toISOString().slice(0, 10));
  return out;
}
""",
"apps/api/src/reservation/reservation.cron.ts": """import { Injectable } from '@nestjs/common';
import { Cron } from '@nestjs/schedule';
import { LessThan, Repository } from 'typeorm';
import { Reservation } from './reservation.entity';
import { ReservationService } from './reservation.service';
import { ReservationStatus as S } from './reservation-status';

@Injectable()
export class ReservationCron {
  constructor(private readonly repo: Repository<Reservation>, private readonly reservations: ReservationService) {}

  // Unpaid holds die here. The Redis locks expire on their own at the same moment.
  @Cron('* * * * *')
  async expireHolds() {
    const stale = await this.repo.find({ where: { status: S.PENDING, hold_exp_at: LessThan(new Date()) } });
    for (const r of stale) await this.reservations.expire(r);
  }

  @Cron('0 12 * * *')
  async completeStays() {
    const today = new Date().toISOString().slice(0, 10);
    const done = await this.repo.find({ where: { status: S.CHECKED_IN, check_out: today } });
    for (const r of done) await this.reservations.complete(r.id);
  }
}
""",
"apps/api/src/payment/payment.entity.ts": """import { Column, Entity, PrimaryGeneratedColumn } from 'typeorm';

@Entity('payments')
export class Payment {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column() reservation_id: string;
  @Column({ nullable: true }) pg_tid: string;
  @Column('int') amt: number;
  @Column({ length: 2, default: 'RQ' }) st: string;
  @Column('timestamptz', { nullable: true }) paid_at: Date;
  @Column('int', { default: 0 }) rfnd_amt: number;
}
""",
"apps/api/src/payment/payment.service.ts": """import { Injectable } from '@nestjs/common';
import { Repository } from 'typeorm';
import { Reservation } from '../reservation/reservation.entity';
import { Payment } from './payment.entity';

@Injectable()
export class PaymentService {
  constructor(private readonly repo: Repository<Payment>) {}

  async openCheckout(r: Reservation): Promise<string> {
    const payment = await this.repo.save({ reservation_id: r.id, amt: r.total_amt, st: 'RQ' });
    const res = await fetch(`${process.env.PAYGATE_API_URL}/v1/checkouts`, {
      method: 'POST',
      body: JSON.stringify({ orderId: payment.id, amount: r.total_amt, returnUrl: `/reservations/${r.id}` }),
    });
    return (await res.json()).checkoutUrl;
  }

  async approve(orderId: string, tid: string) {
    const p = await this.repo.findOneByOrFail({ id: orderId });
    if (p.st === 'OK') return p; // PayGate retries webhooks; the second delivery is a no-op.
    p.st = 'OK';
    p.pg_tid = tid;
    p.paid_at = new Date();
    return this.repo.save(p);
  }

  async refund(reservationId: string) {
    const p = await this.repo.findOneBy({ reservation_id: reservationId, st: 'OK' });
    if (!p) return;
    await fetch(`${process.env.PAYGATE_API_URL}/v1/payments/${p.pg_tid}/cancel`, { method: 'POST' });
    p.st = 'RF';
    p.rfnd_amt = p.amt;
    await this.repo.save(p);
  }
}
""",
"apps/api/src/payment/paygate.webhook.ts": """import { Controller, Headers, Post, Req, UnauthorizedException } from '@nestjs/common';
import { createHmac, timingSafeEqual } from 'node:crypto';
import { ReservationService } from '../reservation/reservation.service';
import { PaymentService } from './payment.service';

@Controller('webhooks/paygate')
export class PaygateWebhook {
  constructor(private readonly payments: PaymentService, private readonly reservations: ReservationService) {}

  @Post()
  async handle(@Req() req, @Headers('x-paygate-signature') signature: string) {
    const expected = createHmac('sha256', process.env.PAYGATE_SECRET).update(req.rawBody).digest('hex');
    if (!signature || !timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) throw new UnauthorizedException();

    const { type, orderId, tid } = req.body;
    if (type === 'PAYMENT_APPROVED') {
      const payment = await this.payments.approve(orderId, tid);
      await this.reservations.markPaid(payment.reservation_id);
    }
    return { ok: true };
  }
}
""",
"apps/api/src/payout/payout.entity.ts": """import { Column, Entity, PrimaryGeneratedColumn } from 'typeorm';

@Entity('payouts')
export class Payout {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column() host_id: string;
  @Column({ length: 6 }) period_ym: string;
  @Column('int') gross_amt: number;
  @Column('int') fee_amt: number;
  @Column('int') net_amt: number;
  @Column({ length: 1, default: 'N' }) sent_yn: string;
}
""",
"apps/api/src/payout/payout.cron.ts": """import { Injectable } from '@nestjs/common';
import { Cron } from '@nestjs/schedule';
import { DataSource } from 'typeorm';
import { Payout } from './payout.entity';

export const PLATFORM_FEE_RATE = 0.12;

@Injectable()
export class PayoutCron {
  constructor(private readonly db: DataSource) {}

  // 1st of each month, 03:00. Sums last month's COMPLETED stays per host.
  @Cron('0 3 1 * *')
  async monthlyPayout() {
    const ym = lastMonth();
    const rows: { host_id: string; gross: number }[] = await this.db.query(
      `select l.host_id, sum(r.total_amt)::int as gross
         from reservations r join listings l on l.id = r.listing_id
        where r.status = 'COMPLETED' and to_char(r.check_out, 'YYYYMM') = $1
        group by l.host_id`,
      [ym],
    );
    for (const row of rows) {
      const fee = Math.round(row.gross * PLATFORM_FEE_RATE);
      await this.db.getRepository(Payout).save({ host_id: row.host_id, period_ym: ym, gross_amt: row.gross, fee_amt: fee, net_amt: row.gross - fee, sent_yn: 'N' });
    }
  }
}

function lastMonth(): string {
  const d = new Date();
  d.setMonth(d.getMonth() - 1);
  return `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}`;
}
""",
"apps/api/src/payout/payout.controller.ts": """import { Controller, Get, Param, Post, Req, UseGuards } from '@nestjs/common';
import { Role } from '../auth/role.enum';
import { Roles, RolesGuard } from '../auth/roles.guard';
import { DataSource } from 'typeorm';
import { Payout } from './payout.entity';

@Controller('payouts')
@UseGuards(RolesGuard)
export class PayoutController {
  constructor(private readonly db: DataSource) {}

  @Get('mine')
  @Roles(Role.HOST)
  mine(@Req() req) {
    return this.db.getRepository(Payout).find({ where: { host_id: req.user.id } });
  }

  // Finance wires the money by hand, then an admin marks the row as sent.
  @Post(':id/mark-sent')
  @Roles(Role.ADMIN)
  markSent(@Param('id') id: string) {
    return this.db.getRepository(Payout).update(id, { sent_yn: 'Y' });
  }
}
""",
"apps/api/src/review/review.entity.ts": """import { Column, CreateDateColumn, Entity, PrimaryGeneratedColumn } from 'typeorm';

@Entity('reviews')
export class Review {
  @PrimaryGeneratedColumn('uuid') id: string;
  @Column({ unique: true }) reservation_id: string;
  @Column('int') rating: number;
  @Column('text') body: string;
  @CreateDateColumn() created_at: Date;
}
""",
"apps/api/src/review/review.controller.ts": """import { BadRequestException, Body, Controller, Post, Req, UseGuards } from '@nestjs/common';
import { Role } from '../auth/role.enum';
import { Roles, RolesGuard } from '../auth/roles.guard';
import { DataSource } from 'typeorm';
import { Reservation } from '../reservation/reservation.entity';
import { Review } from './review.entity';

@Controller('reviews')
@UseGuards(RolesGuard)
export class ReviewController {
  constructor(private readonly db: DataSource) {}

  @Post()
  @Roles(Role.GUEST)
  async create(@Req() req, @Body() dto: { reservationId: string; rating: number; body: string }) {
    const r = await this.db.getRepository(Reservation).findOneByOrFail({ id: dto.reservationId, guest_id: req.user.id });
    if (r.status !== 'COMPLETED') throw new BadRequestException('review only after the stay');
    return this.db.getRepository(Review).save({ reservation_id: r.id, rating: dto.rating, body: dto.body });
  }
}
""",
"apps/api/src/admin/admin.controller.ts": """import { Controller, Get, Param, Patch, UseGuards } from '@nestjs/common';
import { Role } from '../auth/role.enum';
import { Roles, RolesGuard } from '../auth/roles.guard';
import { DataSource } from 'typeorm';
import { User } from '../auth/user.entity';
import { Reservation } from '../reservation/reservation.entity';
import { ListingService } from '../listing/listing.service';

@Controller('admin')
@UseGuards(RolesGuard)
@Roles(Role.ADMIN)
export class AdminController {
  constructor(private readonly db: DataSource, private readonly listings: ListingService) {}

  @Get('users')
  users() {
    return this.db.getRepository(User).find();
  }

  @Patch('users/:id/suspend')
  suspend(@Param('id') id: string) {
    return this.db.getRepository(User).update(id, { susp_yn: 'Y' });
  }

  @Get('reservations')
  reservations() {
    return this.db.getRepository(Reservation).find();
  }

  @Patch('listings/:id/hide')
  hide(@Param('id') id: string) {
    return this.listings.setStatus('admin', id, 'H');
  }
}
""",
"apps/web/package.json": '{ "name": "web", "private": true, "scripts": { "dev": "next dev -p 3000", "build": "next build" }, "dependencies": { "next": "16.4.6", "react": "19.3.0", "react-dom": "19.3.0", "@tanstack/react-query": "^5" } }\n',
"apps/web/src/middleware.ts": """import { NextRequest, NextResponse } from 'next/server';
import { jwtDecode } from 'jwt-decode';

// Path prefix -> role that may open it. Anything not listed is public.
const GATES: [string, string][] = [
  ['/reservations', 'GUEST'],
  ['/host', 'HOST'],
  ['/admin', 'ADMIN'],
];

export function middleware(req: NextRequest) {
  const gate = GATES.find(([prefix]) => req.nextUrl.pathname.startsWith(prefix));
  if (!gate) return NextResponse.next();
  const token = req.cookies.get('sh_token')?.value;
  if (!token) return NextResponse.redirect(new URL('/login', req.url));
  const { role } = jwtDecode<{ role: string }>(token);
  if (role !== gate[1]) return NextResponse.redirect(new URL('/', req.url));
  return NextResponse.next();
}
""",
"apps/web/src/lib/api.ts": """export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api${path}`, { credentials: 'include', ...init });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
""",
"apps/web/src/app/page.tsx": """import { api } from '@/lib/api';
import { SearchBar } from './_parts/SearchBar';
import { ListingCard } from './_parts/ListingCard';

export default async function Home({ searchParams }) {
  const listings = await api<any[]>(`/listings?${new URLSearchParams(searchParams)}`);
  return (
    <main>
      <SearchBar />
      <section className="grid">{listings.map((l) => <ListingCard key={l.id} listing={l} />)}</section>
    </main>
  );
}
""",
"apps/web/src/app/login/page.tsx": "import { LoginForm } from './LoginForm';\n\nexport default function Login() {\n  return <LoginForm />;\n}\n",
"apps/web/src/app/listings/[id]/page.tsx": """import { api } from '@/lib/api';
import { PhotoGallery } from './PhotoGallery';
import { BookingBox } from './BookingBox';
import { ReviewList } from './ReviewList';

export default async function ListingDetail({ params }) {
  const listing = await api<any>(`/listings/${params.id}`);
  return (
    <main>
      <PhotoGallery keys={listing.photo_keys} />
      <h1>{listing.title}</h1>
      {/* BookingBox posts to /reservations, then sends the browser to the PayGate checkoutUrl */}
      <BookingBox listing={listing} />
      <ReviewList listingId={listing.id} />
    </main>
  );
}
""",
"apps/web/src/app/reservations/page.tsx": """import { api } from '@/lib/api';
import { ReservationRow } from './ReservationRow';

export default async function MyReservations() {
  const rows = await api<any[]>('/reservations/mine');
  return <main><h1>My trips</h1>{rows.map((r) => <ReservationRow key={r.id} r={r} />)}</main>;
}
""",
"apps/web/src/app/reservations/[id]/page.tsx": """import { api } from '@/lib/api';
import { StatusTimeline } from './StatusTimeline';
import { CancelButton } from './CancelButton';
import { ReviewForm } from './ReviewForm';

export default async function ReservationDetail({ params }) {
  const r = await api<any>(`/reservations/mine`).then((rows: any[]) => rows.find((x) => x.id === params.id));
  return (
    <main>
      <StatusTimeline status={r.status} />
      {['PAID', 'CONFIRMED'].includes(r.status) && <CancelButton id={r.id} />}
      {r.status === 'COMPLETED' && <ReviewForm reservationId={r.id} />}
    </main>
  );
}
""",
"apps/web/src/app/host/listings/page.tsx": """import { ListingEditor } from './ListingEditor';
import { PhotoUploader } from './PhotoUploader';

export default function HostListings() {
  return <main><h1>My listings</h1><ListingEditor /><PhotoUploader /></main>;
}
""",
"apps/web/src/app/host/reservations/page.tsx": """import { api } from '@/lib/api';
import { HostReservationTable } from './HostReservationTable';

export default async function HostReservations() {
  const rows = await api<any[]>('/reservations/hosting');
  // Row actions: Confirm (PAID -> CONFIRMED), Check in (CONFIRMED -> CHECKED_IN)
  return <main><h1>Incoming reservations</h1><HostReservationTable rows={rows} /></main>;
}
""",
"apps/web/src/app/host/payouts/page.tsx": """import { api } from '@/lib/api';

export default async function HostPayouts() {
  const rows = await api<any[]>('/payouts/mine');
  return <main><h1>Payouts</h1><table>{rows.map((p) => <tr key={p.id}><td>{p.period_ym}</td><td>{p.net_amt}</td><td>{p.sent_yn === 'Y' ? 'Sent' : 'Pending'}</td></tr>)}</table></main>;
}
""",
"apps/web/src/app/admin/users/page.tsx": """import { api } from '@/lib/api';
import { UserTable } from './UserTable';

export default async function AdminUsers() {
  return <main><h1>Users</h1><UserTable rows={await api<any[]>('/admin/users')} /></main>;
}
""",
"apps/web/src/app/admin/reservations/page.tsx": """import { api } from '@/lib/api';
import { AdminReservationTable } from './AdminReservationTable';

export default async function AdminReservations() {
  // Row action: Force cancel (any PAID or CONFIRMED reservation, no 24h rule)
  return <main><h1>All reservations</h1><AdminReservationTable rows={await api<any[]>('/admin/reservations')} /></main>;
}
""",
}

LEDGER = {
"README.md": "# ledger-cli\n\n    uv sync\n    uv run ledger --help\n",
"pyproject.toml": """[project]
name = "ledger-cli"
version = "0.4.0"
requires-python = ">=3.12"
dependencies = ["typer", "rich"]

[project.scripts]
ledger = "ledger.cli:app"
""",
"crontab.example": "# nightly: pick up bank exports dropped by the finance team, then mail the month so far\n30 2 * * * cd /srv/ledger && uv run ledger import /srv/drop/*.csv && uv run ledger categorize && uv run ledger report --email\n",
"ledger/__init__.py": "",
"ledger/cli.py": '''"""Command line entry point."""
import glob
from pathlib import Path

import typer

from . import categorize as cat
from . import db, importer, report as rpt

app = typer.Typer(no_args_is_help=True)


@app.command("import")
def import_(paths: list[str], bank: str = typer.Option("auto", help="kb | shinhan | auto")):
    """Read bank CSV exports into the txns table. Each file is one run."""
    for pattern in paths:
        for path in glob.glob(pattern):
            importer.import_file(Path(path), bank)


@app.command()
def categorize(rerun: bool = False):
    """Apply rules to uncategorized transactions. --rerun clears previous rule matches first."""
    cat.run(rerun)


@app.command()
def report(month: str = typer.Option(None, help="YYYY-MM, default: this month"), email: bool = False):
    """Print spend per category for a month. --email also sends it to REPORT_TO."""
    rpt.run(month, email)


@app.command()
def doctor():
    """Check the database: orphan transactions, duplicate hashes, runs stuck before DONE."""
    db.doctor()


rule_app = typer.Typer()
app.add_typer(rule_app, name="rule")


@rule_app.command("add")
def rule_add(pattern: str, category: str, priority: int = 100):
    """Add a categorization rule. Lower priority number wins."""
    db.conn().execute("insert into rules(pattern, category, prio) values (?, ?, ?)", (pattern, category, priority))
    db.conn().commit()


@rule_app.command("list")
def rule_list():
    for row in db.conn().execute("select id, pattern, category, prio from rules order by prio"):
        typer.echo(row)
''',
"ledger/db.py": '''"""SQLite storage. The file lives at $LEDGER_DB, default ~/.ledger/ledger.db."""
import os
import sqlite3
from functools import cache
from pathlib import Path

SCHEMA = """
create table if not exists accounts (
  id integer primary key,
  bank text not null,
  acct_no_mask text not null,
  alias text,
  unique (bank, acct_no_mask)
);
create table if not exists runs (
  id integer primary key,
  src_file text not null,
  status text not null default 'STARTED',
  row_cnt integer default 0,
  dup_cnt integer default 0,
  err_msg text,
  started_at text default current_timestamp
);
create table if not exists txns (
  id integer primary key,
  account_id integer not null references accounts(id),
  run_id integer not null references runs(id),
  txn_dt text not null,
  amt integer not null,
  dr_cr text not null,
  memo_raw text,
  cat text,
  cat_src text,
  row_hash text not null unique
);
create table if not exists rules (
  id integer primary key,
  pattern text not null,
  category text not null,
  prio integer not null default 100
);
"""


@cache
def conn() -> sqlite3.Connection:
    path = Path(os.environ.get("LEDGER_DB", Path.home() / ".ledger" / "ledger.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path)
    c.executescript(SCHEMA)
    return c


def doctor() -> None:
    c = conn()
    stuck = c.execute("select id, src_file, status from runs where status not in ('DONE', 'FAILED')").fetchall()
    orphans = c.execute("select count(*) from txns where account_id not in (select id from accounts)").fetchone()[0]
    print(f"stuck runs: {len(stuck)}, orphan txns: {orphans}")
''',
"ledger/importer.py": '''"""CSV import. One file = one row in `runs`, moving STARTED -> PARSED -> DONE, or FAILED."""
import csv
import hashlib
from pathlib import Path

from . import db
from .banks import detect, PARSERS


def import_file(path: Path, bank: str = "auto") -> int:
    c = db.conn()
    run_id = c.execute("insert into runs(src_file) values (?)", (str(path),)).lastrowid
    c.commit()
    try:
        with path.open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        parse = PARSERS[detect(rows[0]) if bank == "auto" else bank]
        parsed = [parse(r) for r in rows]
        c.execute("update runs set status = 'PARSED', row_cnt = ? where id = ?", (len(parsed), run_id))

        dups = 0
        for p in parsed:
            account_id = _account(p["bank"], p["acct_no"])
            # Same bank line imported twice (overlapping exports) must not double count.
            row_hash = hashlib.sha1(f"{account_id}|{p['date']}|{p['amount']}|{p['memo']}".encode()).hexdigest()
            cur = c.execute(
                "insert or ignore into txns(account_id, run_id, txn_dt, amt, dr_cr, memo_raw, row_hash) values (?,?,?,?,?,?,?)",
                (account_id, run_id, p["date"], abs(p["amount"]), "D" if p["amount"] < 0 else "C", p["memo"], row_hash),
            )
            dups += cur.rowcount == 0
        c.execute("update runs set status = 'DONE', dup_cnt = ? where id = ?", (dups, run_id))
        c.commit()
    except Exception as e:  # the run row is the audit trail, so the failure is recorded, not raised away
        c.rollback()
        c.execute("update runs set status = 'FAILED', err_msg = ? where id = ?", (str(e)[:500], run_id))
        c.commit()
        raise
    return run_id


def _account(bank: str, acct_no: str) -> int:
    c = db.conn()
    mask = "*" * (len(acct_no) - 4) + acct_no[-4:]  # only the last 4 digits are ever stored
    c.execute("insert or ignore into accounts(bank, acct_no_mask) values (?, ?)", (bank, mask))
    return c.execute("select id from accounts where bank = ? and acct_no_mask = ?", (bank, mask)).fetchone()[0]
''',
"ledger/banks.py": '''"""Per-bank CSV dialects. Add a bank: write a parser, register it, teach detect() its header."""


def _kb(r: dict) -> dict:
    out, inn = int(r["출금액"] or 0), int(r["입금액"] or 0)
    return {"bank": "kb", "acct_no": r["계좌번호"], "date": r["거래일시"][:10], "amount": inn - out, "memo": r["적요"]}


def _shinhan(r: dict) -> dict:
    return {"bank": "shinhan", "acct_no": r["Account"], "date": r["Date"], "amount": int(r["Amount"]), "memo": r["Description"]}


PARSERS = {"kb": _kb, "shinhan": _shinhan}


def detect(first_row: dict) -> str:
    if "적요" in first_row:
        return "kb"
    if "Description" in first_row:
        return "shinhan"
    raise ValueError(f"unknown bank export, columns: {list(first_row)}")
''',
"ledger/categorize.py": '''"""Rule matching. First matching rule by ascending prio wins; no match leaves cat NULL."""
import re

from . import db

FALLBACK = "uncategorized"


def run(rerun: bool = False) -> int:
    c = db.conn()
    if rerun:
        # Manual categories (cat_src = 'M') are a person's decision and survive a rerun.
        c.execute("update txns set cat = null, cat_src = null where cat_src = 'R'")
    rules = [(re.compile(p, re.I), cat) for p, cat in c.execute("select pattern, category from rules order by prio")]
    n = 0
    for txn_id, memo in c.execute("select id, memo_raw from txns where cat is null and dr_cr = 'D'").fetchall():
        for rx, cat in rules:
            if rx.search(memo or ""):
                c.execute("update txns set cat = ?, cat_src = 'R' where id = ?", (cat, txn_id))
                n += 1
                break
    c.commit()
    return n
''',
"ledger/report.py": '''"""Monthly spend per category. Only debits count; credits (income, refunds) are listed separately."""
import os
import smtplib
from datetime import date
from email.message import EmailMessage

from . import db
from .categorize import FALLBACK

OVER_BUDGET_RATIO = 1.2


def run(month: str | None, email: bool) -> str:
    month = month or date.today().strftime("%Y-%m")
    rows = db.conn().execute(
        "select coalesce(cat, ?), sum(amt) from txns where dr_cr = 'D' and substr(txn_dt, 1, 7) = ? group by 1 order by 2 desc",
        (FALLBACK, month),
    ).fetchall()
    prev = dict(db.conn().execute(
        "select coalesce(cat, ?), sum(amt) from txns where dr_cr = 'D' and substr(txn_dt, 1, 7) = ? group by 1",
        (FALLBACK, _prev(month)),
    ).fetchall())
    lines = [f"{month} spend"]
    for cat, total in rows:
        flag = "  !! over" if prev.get(cat) and total > prev[cat] * OVER_BUDGET_RATIO else ""
        lines.append(f"{cat:<20}{total:>12,}{flag}")
    text = "\\n".join(lines)
    print(text)
    if email:
        _send(text, month)
    return text


def _prev(month: str) -> str:
    y, m = map(int, month.split("-"))
    return f"{y - (m == 1)}-{(m - 2) % 12 + 1:02d}"


def _send(text: str, month: str) -> None:
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = f"Ledger {month}", os.environ["SMTP_FROM"], os.environ["REPORT_TO"]
    msg.set_content(text)
    with smtplib.SMTP(os.environ["SMTP_HOST"], 587) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.send_message(msg)
''',
"tests/test_import.py": '''from ledger import db, importer


def test_same_file_twice_adds_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("LEDGER_DB", str(tmp_path / "t.db"))
    f = tmp_path / "kb.csv"
    f.write_text("계좌번호,거래일시,출금액,입금액,적요\\n110123456789,2026-11-03 12:01,8900,0,스타벅스\\n", encoding="utf-8")
    importer.import_file(f)
    run2 = importer.import_file(f)
    assert db.conn().execute("select count(*) from txns").fetchone()[0] == 1
    assert db.conn().execute("select dup_cnt from runs where id = ?", (run2,)).fetchone()[0] == 1
''',
}


def build(root, files):
    for rel, body in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "fixture"], cwd=root, check=True)


if __name__ == "__main__":
    out = sys.argv[1]
    build(os.path.join(out, "stayhub"), STAYHUB)
    build(os.path.join(out, "ledger-cli"), LEDGER)
    print(f"built {out}/stayhub ({len(STAYHUB)} files) and {out}/ledger-cli ({len(LEDGER)} files)")
