# App Store Connect API steps that need no browser once the team API key exists. Run from the mobile dir
# (the one holding fastlane/ and the Gemfile) so fastlane's Spaceship is on the load path, with the key in
# the environment from the Keychain:
#
#   bash <skill>/scripts/secret.sh env ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 -- \
#     bundle exec ruby <skill>/scripts/asc.rb <command> ...
#
#   bundle-ids [--platform=MAC_OS] ID...
#                               register each App ID that does not exist yet (iOS unless --platform says otherwise)
#   app BUNDLE_ID               print the App Store Connect app record for it, or "missing"
#   internal-group BUNDLE_ID NAME
#                               create an internal TestFlight group that gets every build automatically
#
# Prints ids and names only; the key never leaves the environment.
require "spaceship"

Spaceship::ConnectAPI.token = Spaceship::ConnectAPI::Token.create(
  key_id: ENV.fetch("ASC_KEY_ID"), issuer_id: ENV.fetch("ASC_ISSUER_ID"),
  key: ENV.fetch("ASC_KEY_P8_BASE64"), is_key_content_base64: true
)

def app_for(bundle_id)
  Spaceship::ConnectAPI::App.find(bundle_id)
end

case ARGV.shift
when "bundle-ids"
  # --platform=MAC_OS is for mobile:macos-release; without it the App IDs are iOS, as before.
  platform = ARGV.first.to_s.start_with?("--platform=") ? ARGV.shift.delete_prefix("--platform=") : "IOS"
  abort("platform must be IOS or MAC_OS, got #{platform}") unless %w[IOS MAC_OS].include?(platform)
  ARGV.each do |id|
    if Spaceship::ConnectAPI::BundleId.find(id)
      puts "exists #{id}"
    else
      # Portal names allow letters, digits and spaces only.
      Spaceship::ConnectAPI::BundleId.create(name: id.tr(".", " "), platform: platform, identifier: id)
      puts "created #{id}"
    end
  end
when "app"
  app = app_for(ARGV.fetch(0))
  puts app ? "app #{app.id} #{app.name}" : "missing #{ARGV[0]}"
when "internal-group"
  bundle_id, name = ARGV.fetch(0), ARGV.fetch(1)
  app = app_for(bundle_id) or abort("no App Store Connect app record for #{bundle_id} yet")
  if app.get_beta_groups.any? { |g| g.is_internal_group && g.name == name }
    puts "exists internal group #{name}"
  else
    app.create_beta_group(group_name: name, is_internal_group: true, has_access_to_all_builds: true)
    puts "created internal group #{name} (gets every build automatically)"
  end
else
  abort "usage: asc.rb bundle-ids [--platform=MAC_OS] ID... | app BUNDLE_ID | internal-group BUNDLE_ID NAME"
end
