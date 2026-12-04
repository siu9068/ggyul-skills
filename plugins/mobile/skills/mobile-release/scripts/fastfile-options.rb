# Checks every action call in a Fastfile against the installed fastlane's real option list, so a typo'd
# option key fails here instead of on the first real upload (fastlane lanes --json does not catch it).
# Usage (from apps/mobile): bundle exec ruby <skill>/scripts/fastfile-options.rb fastlane/Fastfile
require "fastlane"
Fastlane.load_actions
Fastlane::PluginManager.new.load_plugins

calls = Hash.new { |h, k| h[k] = [] }
File.read(ARGV.fetch(0)).scan(/\b([a-z_]+)\(\s*((?:[^()]|\([^()]*\))*)\)/m) do |name, args|
  keys = args.scan(/(?:^|[,(\s])([a-z0-9_]+):(?!:)/).flatten
  next if keys.empty?

  calls[name].concat(keys)
  calls["match"].concat(keys) if name == "signing_match" # the Fastfile's wrapper passes its keys through
end
bad = 0
calls.each do |name, keys|
  klass = Fastlane::Actions.action_class_ref(name)
  next unless klass # a Ruby helper, not an action

  known = klass.available_options.map { |o| (o.respond_to?(:key) ? o.key : o[0]).to_s }
  unknown = keys.uniq - known
  bad += unknown.size
  puts unknown.empty? ? "ok #{name}" : "unknown option for #{name}: #{unknown.join(', ')}"
end
exit(bad.zero? ? 0 : 1)
