-- Demo: the V1 admin A001 becomes the discharge-desk nurse N001 (Kavya Raman, made-up). Safe to run twice.
do $$ begin
  if exists (select 1 from admins where id = 'A001') and not exists (select 1 from admins where id = 'N001') then
    update admins set id = 'N001', name = 'Kavya Raman' where id = 'A001';
    update staff_devices set staff_id = 'N001' where staff_role = 'management' and staff_id = 'A001';
    update sessions set revoked_at = now() where role = 'management' and subject_id = 'A001' and revoked_at is null;
  end if;
end $$;
