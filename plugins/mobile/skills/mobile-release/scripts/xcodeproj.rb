#!/usr/bin/env ruby
# Edits a committed .xcodeproj with the xcodeproj gem that fastlane already bundles.
# Run it through the fastlane bundle: `bundle exec ruby xcodeproj.rb <command> ...`
#
#   info         <proj.xcodeproj>
#   add-config   <proj.xcodeproj> <New> <From>          idempotent, copies From for the project and every target
#   set          <proj.xcodeproj> <target> <config> KEY=VALUE...
#   share-scheme <proj.xcodeproj> <target>              idempotent, creates xcshareddata/xcschemes/<target>.xcscheme
require 'xcodeproj'

USAGE = File.read(__FILE__)[/^#   info.*?\n(?=require)/m]
cmd, path, *args = ARGV
abort USAGE unless cmd && path && File.directory?(path)
project = Xcodeproj::Project.open(path)

def find_target(project, name)
  project.targets.find { |t| t.name == name } or abort "no target named #{name}"
end

# Shared schemes of this project file: { scheme name => [target names it builds] }.
def shared_schemes(path)
  Dir[File.join(path, 'xcshareddata/xcschemes/*.xcscheme')].sort.to_h do |file|
    scheme = Xcodeproj::XCScheme.new(file)
    targets = scheme.build_action.entries.flat_map { |e| e.buildable_references.map(&:target_name) }
    [File.basename(file, '.xcscheme'), targets]
  end
end

# The xcconfig a configuration is based on, as a path relative to the project dir.
def xcconfig(project, config)
  if (ref = config.base_configuration_reference)
    ref.real_path.relative_path_from(project.project_dir).to_s
  elsif (anchor = config.base_configuration_reference_anchor) # Xcode 16 synchronized folder
    File.join(anchor.real_path.relative_path_from(project.project_dir).to_s, config.base_configuration_reference_relative_path)
  else
    '-'
  end
end

case cmd
when 'info'
  puts "objectVersion: #{project.object_version}"
  puts "project configurations: #{project.build_configurations.map(&:name).join(', ')}"
  project.targets.each do |t|
    type = t.respond_to?(:product_type) ? t.product_type : t.isa
    puts "target #{t.name} (#{type})"
    t.build_configurations.each do |c|
      s = c.build_settings
      puts "  #{c.name}: PRODUCT_BUNDLE_IDENTIFIER=#{s['PRODUCT_BUNDLE_IDENTIFIER'] || '-'} " \
           "CODE_SIGN_STYLE=#{s['CODE_SIGN_STYLE'] || '-'} xcconfig=#{xcconfig(project, c)}"
    end
  end
  schemes = shared_schemes(path)
  puts 'shared schemes: (none)' if schemes.empty?
  schemes.each { |name, targets| puts "shared scheme #{name}: builds #{targets.join(', ')}" }

when 'add-config'
  new_name, from = args
  abort USAGE unless new_name && from
  lists = [['project', project.build_configuration_list]] +
          project.targets.map { |t| ["target #{t.name}", t.build_configuration_list] }
  added = 0
  lists.each do |owner, list|
    if list[new_name]
      puts "skipped #{owner}: #{new_name} exists"
      next
    end
    source = list[from] or abort "#{owner} has no #{from} configuration; nothing saved"
    copy = project.new(Xcodeproj::Project::Object::XCBuildConfiguration)
    copy.name = new_name
    copy.build_settings = Marshal.load(Marshal.dump(source.build_settings)) # deep copy
    copy.base_configuration_reference = source.base_configuration_reference
    copy.base_configuration_reference_anchor = source.base_configuration_reference_anchor
    copy.base_configuration_reference_relative_path = source.base_configuration_reference_relative_path
    list.build_configurations << copy
    added += 1
    puts "added #{owner}: #{new_name} (copy of #{from})"
  end
  project.save if added > 0

when 'set'
  target_name, config_name, *pairs = args
  abort USAGE if pairs.empty?
  config = find_target(project, target_name).build_configuration_list[config_name] or
    abort "target #{target_name} has no #{config_name} configuration"
  changed = 0
  pairs.each do |pair|
    key, value = pair.split('=', 2)
    abort "not KEY=VALUE: #{pair}" unless value
    old = config.build_settings[key]
    # A conditional variant such as CODE_SIGN_IDENTITY[sdk=iphoneos*] on the same configuration beats the plain
    # key where its condition matches (measured), so the value set here would not apply: remove it.
    config.build_settings.keys.select { |k| k.start_with?("#{key}[") }.each do |k|
      puts "#{target_name} #{config_name} #{k}: #{config.build_settings.delete(k).inspect} -> removed (it would win over #{key})"
      changed += 1
    end
    puts "#{target_name} #{config_name} #{key}: #{old.inspect} -> #{value.inspect}"
    next if old == value
    config.build_settings[key] = value
    changed += 1
  end
  project.save if changed > 0

when 'share-scheme'
  target = find_target(project, args[0])
  name, = shared_schemes(path).find { |_, targets| targets.include?(target.name) }
  if name
    puts "skipped: shared scheme #{name} already builds #{target.name}"
  else
    scheme = Xcodeproj::XCScheme.new
    scheme.configure_with_targets(target, nil, launch_target: true) # build, run, profile, archive
    scheme.save_as(path, target.name, true)
    puts "created shared scheme #{target.name}"
  end

else
  abort USAGE
end
